"""Acceptance tests for the approved staff-controlled kitchen and cash workflow."""

import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import update

from dhaba.backend.models import Food
from dhaba.backend.services.delivery import DeliveryService
from tests.test_audit_regressions import auth, cart, login, restaurant


async def test_advance_cash_gate_fifo_slots_and_verified_events(client, restaurant):
    food, option, _ = restaurant
    customer = auth((await login(client, "customer"))["access_token"])
    staff_account = await login(client, "kitchen")
    staff = auth(staff_account["access_token"])
    admin_account = await login(client, "admin")
    admin = auth(admin_account["access_token"])
    orders = []
    for method in ("advance_deposit", "pickup", "pickup"):
        placed = await client.post("/orders", headers=customer, json=cart(food, option, 1, method=method))
        assert placed.status_code == 201, placed.text
        assert placed.json()["status"] == "waiting"
        assert placed.json()["payment_status"] == "pending"
        orders.append(placed.json()["id"])
    advance, pickup, later_pickup = orders
    kitchen = f"/kitchen/orders/{advance}"
    track = f"/orders/{advance}/track"
    payment = (await client.get(f"/payments/order/{advance}", headers=customer)).json()
    verify = f"/payments/verify/{payment['id']}"

    waiting = (await client.get("/kitchen/queue", headers=staff)).json()
    assert [row["id"] for row in waiting] == orders
    assert waiting[0]["preparation_block_reason"] == "Advance cash verification is required"
    board_response = await client.get("/kitchen/board", headers=staff)
    assert board_response.headers["cache-control"] == "no-store"
    board = board_response.json()
    assert board["waiting"] == waiting
    assert board["active"] == [] and board["status"]["slots_available"] == 2
    assert (await client.get(track, headers=customer)).json()["preparation_block_reason"]
    assert (await client.post(f"{kitchen}/start", headers=staff)).status_code == 409
    assert (await client.put(f"/admin/orders/{advance}/status", headers=admin,
                             json={"status": "preparing"})).status_code == 409
    assert (await client.post(verify, headers=staff)).status_code == 403
    assert (await client.post(f"/kitchen/orders/{later_pickup}/start", headers=staff)).status_code == 409
    assert (await client.post(f"/kitchen/orders/{pickup}/start", headers=staff)).status_code == 200

    checked = await client.post(f"{verify}?record_only=true", headers=admin)
    assert checked.status_code == 200, checked.text
    assert checked.json()["status"] == "verified"
    assert checked.json()["receipt_recorded_by"] == admin_account["user"]["id"]
    tracked = (await client.get(track, headers=customer)).json()
    assert tracked["current_status"] == "waiting"
    assert tracked["preparation_block_reason"] is None
    board = (await client.get("/kitchen/board", headers=staff)).json()
    assert [row["id"] for row in board["waiting"]] == [advance, later_pickup]
    assert board["waiting"][0]["preparation_block_reason"] is None
    assert [row["id"] for row in board["active"]] == [pickup]
    assert board["status"]["slots_available"] == 1
    assert (await client.post(f"/kitchen/orders/{later_pickup}/start", headers=staff)).status_code == 409
    assert (await client.post(f"{kitchen}/start", headers=staff)).status_code == 200
    full = await client.post(f"/kitchen/orders/{later_pickup}/start", headers=staff)
    assert full.status_code == 409 and full.json()["detail"] == "Kitchen at capacity"
    board = (await client.get("/kitchen/board", headers=staff)).json()
    assert [row["id"] for row in board["waiting"]] == [later_pickup]
    assert board["status"]["slots_available"] == 0
    assert (await client.post(f"{kitchen}/update-status", headers=staff, json={"status": "ready"})).status_code == 400
    for status in ("cooked", "ready"):
        changed = await client.post(f"{kitchen}/update-status", headers=staff, json={"status": status})
        assert changed.status_code == 200, changed.text
    assert (await client.post(f"/kitchen/orders/{later_pickup}/start", headers=staff)).status_code == 200
    assert (await client.put(f"/admin/orders/{advance}/status", headers=admin,
                             json={"status": "picked_up"})).status_code == 200
    finalized = await client.post(verify, headers=admin)
    assert finalized.json()["status"] == "paid"
    assert finalized.json()["received_at"] == checked.json()["received_at"]

    inbox = (await client.get("/notifications", headers=customer)).json()
    messages = [row["message"] for row in inbox if row["order_id"] == advance]
    assert sorted(messages) == sorted([
        "Your order is waiting.", "Your cash payment was recorded.", "Your order is preparing.",
        "Your order is cooked.", "Your order is ready.", "Your order is picked up.",
    ])
    logs = (await client.get("/admin/audit", headers=admin)).json()
    order_audit = {row["details"]["status"]: (row["user_id"], row["details"]["before"])
                   for row in logs if row["target_id"] == advance}
    assert order_audit == {
        "preparing": (staff_account["user"]["id"], "waiting"),
        "cooked": (staff_account["user"]["id"], "preparing"),
        "ready": (staff_account["user"]["id"], "cooked"),
        "picked_up": (admin_account["user"]["id"], "ready"),
    }
    assert {row["action"] for row in logs if row["target_id"] == payment["id"]} == {"cash_verified", "cash_finalized"}


async def test_delivery_handoff_timer_and_late_cash_reconciliation(client, restaurant, setup_test_database, monkeypatch):
    food, option, _ = restaurant
    async with setup_test_database.begin() as db:
        await db.execute(update(Food).where(Food.id == food).values(cook_seconds=0.1))

    async def quote_address(self, address):
        assert address == "Customer address"
        return {"fee_cents": 500, "distance_km": 5}

    monkeypatch.setattr(DeliveryService, "quote_address", quote_address)
    customer = auth((await login(client, "customer"))["access_token"])
    outsider = auth((await login(client, "other"))["access_token"])
    staff_account = await login(client, "kitchen")
    staff = auth(staff_account["access_token"])
    admin = auth((await login(client, "admin"))["access_token"])
    request = {**cart(food, option, 1, method="cod", fulfillment="delivery"), "delivery_address": "Customer address"}
    placed = await client.post("/orders", headers=customer, json=request)
    assert placed.status_code == 201, placed.text
    order = placed.json()
    order_id = order["id"]
    kitchen = f"/kitchen/orders/{order_id}"
    dispatch = f"/admin/orders/{order_id}/status"
    started = await client.post(f"{kitchen}/start", headers=staff)
    assert started.status_code == 200, started.text
    assert started.json()["estimated_preparation_seconds"] == 1
    await asyncio.sleep(1.1)
    assert (await client.get(f"/orders/{order_id}", headers=customer)).json()["status"] == "preparing"
    assert (await client.put(dispatch, headers=admin, json={"status": "out_for_delivery"})).status_code == 400
    for status in ("cooked", "ready"):
        assert (await client.post(f"{kitchen}/update-status", headers=staff, json={"status": status})).status_code == 200
    assert (await client.put(dispatch, headers=staff, json={"status": "out_for_delivery"})).status_code == 403
    assert (await client.put(dispatch, headers=admin, json={"status": "delivered"})).status_code == 400
    assert (await client.put(dispatch, headers=admin, json={"status": "out_for_delivery"})).status_code == 200
    assert (await client.put(dispatch, headers=admin, json={"status": "delivered"})).status_code == 200
    assert (await client.get(f"/orders/{order_id}", headers=customer)).json()["payment_status"] == "pending"

    received_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    data = {"order_id": order_id, "amount_cents": order["total_cents"], "received_at": received_at.isoformat()}
    for unauthorized in (customer, outsider, staff):
        assert (await client.post("/payments/reconcile", headers=unauthorized, json=data)).status_code == 403
    assert (await client.post("/payments/reconcile", headers=admin,
                              json={**data, "amount_cents": data["amount_cents"] - 1})).status_code == 400
    assert (await client.post("/payments/reconcile", headers=admin, json={
        **data, "received_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
    })).status_code == 400
    permission = f"/admin/staff/{staff_account['user']['id']}/cash-permission"
    assert (await client.put(permission, headers=admin, json={"can_verify_cash": True})).status_code == 200
    result = await client.post("/payments/reconcile", headers=staff, json=data)
    assert result.status_code == 200, result.text
    receipt = result.json()
    assert (receipt["status"], receipt["receipt_status"], receipt["method"]) == ("paid", "reconciled", "cod")
    assert receipt["receipt_recorded_by"] == staff_account["user"]["id"]
    assert datetime.fromisoformat(receipt["received_at"]).replace(tzinfo=timezone.utc) == received_at
    assert (await client.post("/payments/reconcile", headers=admin, json=data)).json() == receipt
    assert (await client.post("/payments/reconcile", headers=admin, json={
        **data, "received_at": (received_at - timedelta(seconds=1)).isoformat(),
    })).status_code == 409
    assert (await client.post(f"/payments/verify/{receipt['id']}", headers=admin)).json() == receipt
    assert (await client.get(f"/orders/{order_id}", headers=customer)).json()["status"] == "delivered"
    assert (await client.get("/notifications", headers=outsider)).json() == []
    inbox = (await client.get("/notifications", headers=customer)).json()
    assert len([item for item in inbox if item["title"] == "Cash payment received"]) == 1
    assert {"Your order is out for delivery.", "Your order is delivered."} <= {item["message"] for item in inbox}

    logs = (await client.get("/admin/audit", headers=admin)).json()
    cash = [row for row in logs if row["target_id"] == receipt["id"]]
    assert len(cash) == 1 and cash[0]["action"] == "cash_reconciled"
    assert cash[0]["details"] == {
        "order_id": order_id, "amount_cents": order["total_cents"], "method": "cod",
        "status": "paid", "receipt_status": "reconciled",
        "receipt_recorded_by": staff_account["user"]["id"], "received_at": received_at.isoformat(),
    }
    assert {row["details"]["status"] for row in logs if row["target_id"] == order_id} == {
        "preparing", "cooked", "ready", "out_for_delivery", "delivered",
    }


@pytest.mark.parametrize("status", ["cancelled", "rejected"])
async def test_only_receipts_predating_a_terminal_staff_action_are_reconciled(client, restaurant, status):
    food, option, _ = restaurant
    customer = auth((await login(client, "customer"))["access_token"])
    admin = auth((await login(client, "admin"))["access_token"])
    placed = await client.post("/orders", headers=customer, json=cart(food, option, 1))
    assert placed.status_code == 201, placed.text
    order = placed.json()
    receipt_time = datetime.now(timezone.utc).isoformat()
    change = f"/admin/orders/{order['id']}/status"
    for _ in range(2):
        transitioned = await client.put(change, headers=admin, json={"status": status})
        assert transitioned.status_code == 200, transitioned.text

    payload = {"order_id": order["id"], "amount_cents": order["total_cents"],
               "received_at": datetime.now(timezone.utc).isoformat()}
    rejected = await client.post("/payments/reconcile", headers=admin, json=payload)
    assert rejected.status_code == 400, rejected.text
    reconciled = await client.post("/payments/reconcile", headers=admin, json={**payload, "received_at": receipt_time})
    assert reconciled.status_code == 200, reconciled.text
    assert reconciled.json()["receipt_status"] == "reconciled"
    assert (await client.get(f"/orders/{order['id']}", headers=customer)).json()["status"] == status
    logs = (await client.get("/admin/audit", headers=admin)).json()
    assert [row["details"]["status"] for row in logs if row["target_id"] == order["id"]] == [status]
