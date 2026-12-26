"""Regression checks for checkout, cash, RBAC and the kitchen API."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from dhaba.backend.api import websocket
from dhaba.backend.core.config import settings
from dhaba.backend.core.security import hash_password
from dhaba.backend.main import app
from dhaba.backend.models import AuditLog, Category, Customization, DeliveryZone, Food, Ingredient, Order, Recipe, User


def auth(token):
    return {"Authorization": f"Bearer {token}"}


async def login(client, username):
    response = await client.post("/auth/login", json={"username": username, "password": "test-password"})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
async def restaurant(setup_test_database):
    async with setup_test_database.begin() as db:
        password_hash = hash_password("test-password")
        db.add_all([
            User(username=name, email=f"{name}@example.com", role=role, password_hash=password_hash)
            for name, role in (
                ("customer", "customer"), ("other", "customer"),
                ("admin", "admin"), ("kitchen", "kitchen_staff"),
            )
        ])
        category = Category(name="Mains")
        ingredient = Ingredient(name="Flour", unit="g", current_stock=100, minimum_stock=50)
        food = Food(name="Naan", category=category, price=500, cook_seconds=20)
        option = Customization(food=food, name="Topping", price_delta=50)
        db.add_all([food, ingredient, option])
        await db.flush()
        db.add(Recipe(food_id=food.id, ingredient_id=ingredient.id, base_quantity=10,
                      adjust_per_portion=5, adjust_per_customization=2))
        db.add(DeliveryZone(name="Local", max_distance_km=6, rate_per_km=100, min_fee_cents=250))
        return food.id, option.id, ingredient.id


def cart(food, option, quantity=2, *, method="advance_deposit", fulfillment="pickup"):
    return {
        "items": [{
            "food_id": str(food), "quantity": quantity, "portion_size": "large",
            "customization_ids": [str(option)],
        }],
        "pickup_delivery": fulfillment,
        "payment_method": method,
    }


async def stock(sessions, ingredient_id):
    async with sessions() as db:
        return (await db.get(Ingredient, ingredient_id)).current_stock


async def test_customized_checkout_modification_and_exact_cancellation(client, restaurant, setup_test_database):
    food, option, ingredient = restaurant
    owner = auth((await login(client, "customer"))["access_token"])
    admin = auth((await login(client, "admin"))["access_token"])
    request = cart(food, option)
    quote = await client.post("/api/v1/orders/quote", headers=owner, json=request)
    assert quote.status_code == 200, quote.text
    assert quote.json()["total_cents"] == 1155
    assert quote.json()["customization_cents"] == 100
    assert await stock(setup_test_database, ingredient) == 100
    order = await client.post("/api/v1/orders", headers=owner, json=request)
    assert order.status_code == 201, order.text
    result = order.json()
    assert (result["status"], result["payment_status"], result["total_cents"]) == ("waiting", "pending", 1155)
    assert result["items"][0]["price_cents"] == 550
    assert await stock(setup_test_database, ingredient) == 66

    tax = await client.put("/api/v1/admin/taxes", headers=admin, json={"tax_percentage": 12.5})
    assert tax.status_code == 200, tax.text
    assert (await client.get("/api/v1/admin/taxes", headers=admin)).json()["tax_percentage"] == 12.5
    stale = await client.post("/orders", headers=owner, json={**request, "expected_total_cents": 1155})
    assert stale.status_code == 409
    assert await stock(setup_test_database, ingredient) == 66
    modified = await client.post(f"/api/v1/orders/{result['id']}/modify", headers=owner, json={"quantity": 3})
    assert modified.status_code == 200, modified.text
    assert modified.json()["tax_cents"] == 82
    assert await stock(setup_test_database, ingredient) == 49

    low = await client.get("/api/v1/inventory/ingredients/low-stock", headers=admin)
    assert low.status_code == 200, low.text
    assert [row["id"] for row in low.json()] == [str(ingredient)]

    async with setup_test_database.begin() as db:
        recipe = await db.scalar(select(Recipe).where(Recipe.food_id == food))
        recipe.base_quantity = 999
    for _ in range(2):
        cancelled = await client.post(f"/api/v1/orders/{result['id']}/cancel", headers=owner)
        assert cancelled.status_code == 200, cancelled.text
        assert await stock(setup_test_database, ingredient) == 100


async def test_insufficient_real_stock_rolls_back(client, restaurant, setup_test_database):
    food, option, ingredient = restaurant
    owner = auth((await login(client, "customer"))["access_token"])
    response = await client.post("/orders", headers=owner, json=cart(food, option, 7))
    assert response.status_code == 400, response.text
    assert "Insufficient stock" in response.json()["detail"]
    assert await stock(setup_test_database, ingredient) == 100
    assert (await client.get("/orders", headers=owner)).json() == []


async def test_cash_verification_rbac_and_report(client, restaurant, setup_test_database):
    food, option, _ = restaurant
    credentials = await login(client, "customer")
    owner = auth(credentials["access_token"])
    other = auth((await login(client, "other"))["access_token"])
    admin = auth((await login(client, "admin"))["access_token"])
    order = (await client.post("/orders", headers=owner, json=cart(food, option))).json()
    payment = (await client.get(f"/payments/order/{order['id']}", headers=owner)).json()
    for path in (f"/orders/{order['id']}", f"/orders/{order['id']}/track", f"/payments/order/{order['id']}"):
        assert (await client.get(path, headers=other)).status_code == 404
    verify_url = f"/payments/verify/{payment['id']}"
    assert (await client.post(verify_url, headers=owner)).status_code == 403
    result = await client.post(verify_url, headers=admin)
    assert result.status_code == 200, result.text
    assert result.json()["status"] == "paid"
    assert (await client.get(f"/orders/{order['id']}", headers=owner)).json()["status"] == "waiting"
    assert (await client.get("/orders", headers=auth(credentials["refresh_token"]))).status_code == 401
    refresh = await client.post("/auth/refresh-token", json={"refresh_token": credentials["refresh_token"]})
    assert (await client.get("/orders", headers=auth(refresh.json()["access_token"]))).status_code == 200
    listing = await client.get("/admin/staff", headers=admin)
    assert listing.status_code == 200, listing.text
    assert all("password_hash" not in user for user in listing.json())
    report = await client.get("/admin/reports", headers=admin)
    assert report.status_code == 200, report.text
    assert report.json()["total_revenue_cents"] == 0
    assert report.json()["payment_reports"][0]["status"] == "paid"
    async with setup_test_database() as db:
        assert await db.scalar(select(AuditLog).where(AuditLog.action == "cash_received")) is not None


async def test_fifo_capacity_and_cooked_status(client, restaurant, setup_test_database):
    food, option, ingredient = restaurant
    owner = auth((await login(client, "customer"))["access_token"])
    staff = auth((await login(client, "kitchen"))["access_token"])
    admin = auth((await login(client, "admin"))["access_token"])
    orders = []
    for index in range(3):
        result = await client.post("/orders", headers=owner, json=cart(food, option, 1, method="pickup"))
        assert result.status_code == 201, result.text
        order_id = result.json()["id"]
        async with setup_test_database.begin() as db:
            order = await db.get(Order, UUID(order_id))
            order.confirmed_at = datetime.now(timezone.utc) + timedelta(minutes=index)
        orders.append(order_id)

    async def start(index):
        return await client.post(f"/kitchen/orders/{orders[index]}/start", headers=staff)
    queue = await client.get("/kitchen/queue", headers=staff)
    assert queue.status_code == 200, queue.text
    assert [row["id"] for row in queue.json()] == orders
    assert queue.json()[0]["order_items"][0]["food_name"] == "Naan"
    assert (await start(1)).status_code == 409
    for index in (0, 1):
        response = await start(index)
        assert response.status_code == 200, response.text
    assert (await start(2)).status_code == 409
    status = await client.get("/kitchen/status", headers=staff)
    assert status.status_code == 200, status.text
    assert status.json() == {
        "orders_preparing": 2, "orders_waiting": 1,
        "max_simultaneous_preparing": 2, "slots_available": 0,
    }
    assert (await client.post(f"/orders/{orders[0]}/modify", headers=owner, json={"quantity": 2})).status_code == 400
    for next_status in ("cooked", "ready"):
        response = await client.post(f"/kitchen/orders/{orders[0]}/update-status",
                                     headers=staff, json={"status": next_status})
        assert response.status_code == 200, response.text
    assert (await start(2)).status_code == 200
    done = await client.put(f"/admin/orders/{orders[0]}/status", headers=admin, json={"status": "picked_up"})
    assert done.status_code == 200, done.text
    cancelled = await client.post(f"/orders/{orders[1]}/cancel", headers=owner)
    assert cancelled.status_code == 200, cancelled.text
    assert await stock(setup_test_database, ingredient) == 49
    report = (await client.get("/admin/reports", headers=admin)).json()
    assert report["total_revenue_cents"] == 577
    assert report["best_selling_items"] == [{"food_id": str(food), "count": 1}]
    assert report["ingredient_consumption"] == [{"ingredient_id": str(ingredient), "quantity": 17}]


async def test_websocket_owner_initial_status_and_change(client, restaurant, setup_test_database, monkeypatch):
    food, option, _ = restaurant
    owner = (await login(client, "customer"))["access_token"]
    other = (await login(client, "other"))["access_token"]
    result = await client.post("/orders", headers=auth(owner), json=cart(food, option))
    assert result.status_code == 201, result.text
    order_id = result.json()["id"]
    monkeypatch.setattr(websocket, "async_session_factory", setup_test_database)

    from starlette.websockets import WebSocketDisconnect
    from anyio import to_thread

    def can_track():
        browser = TestClient(app)
        path = f"/ws/orders/{order_id}"
        with pytest.raises(WebSocketDisconnect):
            with browser.websocket_connect(path, subprotocols=["dhaba-orders", other]):
                pass
        with browser.websocket_connect(path, subprotocols=["dhaba-orders", owner]) as socket:
            assert socket.accepted_subprotocol == "dhaba-orders"
            assert socket.receive_json()["status"] == "waiting"
            response = browser.post(f"/orders/{order_id}/cancel", headers=auth(owner))
            assert response.status_code == 200, response.text
            assert socket.receive_json()["status"] == "cancelled"
        with browser.websocket_connect(path, subprotocols=["dhaba-orders", owner]) as socket:
            assert socket.receive_json()["status"] == "cancelled"

    await to_thread.run_sync(can_track)


async def test_map_quote_enforces_delivery_limit(client, restaurant, monkeypatch):
    owner = auth((await login(client, "customer"))["access_token"])
    food, option, _ = restaurant
    monkeypatch.setattr(settings, "GOOGLE_MAPS_API_KEY", "test-key")
    monkeypatch.setattr(settings, "RESTAURANT_ADDRESS", "Restaurant")
    distance = 5000

    def respond(request):
        assert request.url.params["destinations"] == "Customer address"
        return httpx2.Response(200, json={
            "status": "OK", "rows": [{"elements": [{"status": "OK", "distance": {"value": distance}}]}],
        })

    real_client = httpx2.AsyncClient
    monkeypatch.setattr(httpx2, "AsyncClient", lambda **_: real_client(transport=httpx2.MockTransport(respond)))
    request = {**cart(food, option, method="cod", fulfillment="delivery"), "delivery_address": "Customer address"}
    response = await client.post("/orders", headers=owner, json=request)
    assert response.status_code == 201, response.text
    assert response.json()["delivery_fee_cents"] == 500
    distance = 1000
    quote = await client.post("/orders/quote", headers=owner, json=request)
    assert quote.status_code == 200, quote.text
    assert quote.json()["delivery_fee_cents"] == 250
    distance = 6500
    response = await client.post("/orders", headers=owner, json=request)
    assert response.status_code == 400, response.text


async def test_auth_rate_limit(client):
    for _ in range(10):
        assert (await client.post("/auth/login", json={"username": "missing", "password": "bad"})).status_code == 401
    assert (await client.post("/auth/login", json={"username": "missing", "password": "bad"})).status_code == 429


@pytest.mark.parametrize("precipitation,minutes,source", [(1, 50, "weather_api"), (0, 30, "weather_api"), (None, 30, "fallback")])
async def test_weather_provider_result_and_fallback(client, monkeypatch, precipitation, minutes, source):
    def respond(_request):
        if precipitation is None:
            return httpx2.Response(503)
        return httpx2.Response(200, json={"current": {"precipitation": precipitation}})

    real_client = httpx2.AsyncClient
    monkeypatch.setattr(httpx2, "AsyncClient", lambda **_: real_client(transport=httpx2.MockTransport(respond)))
    result = await client.get("/api/v1/weather/estimate")
    assert result.status_code == 200, result.text
    assert result.json()["estimated_minutes"] == minutes
    assert result.json()["source"] == source


async def test_menu_stock_recipe_and_support_admin_workflow(client, restaurant):
    food, _, ingredient = restaurant
    owner = auth((await login(client, "customer"))["access_token"])
    other = auth((await login(client, "other"))["access_token"])
    admin = auth((await login(client, "admin"))["access_token"])
    food_list = await client.get("/api/v1/menu/foods?search=naan")
    assert [row["id"] for row in food_list.json()] == [str(food)]
    recipe = await client.put(f"/api/v1/admin/recipes/{food}", headers=admin, json={"recipes": [{
        "ingredient_id": str(ingredient), "base_quantity": 15, "adjust_per_portion": 3, "adjust_per_customization": 0,
    }]})
    assert recipe.status_code == 200, recipe.text
    assert (await client.get("/api/v1/admin/recipes", headers=admin)).json()[0]["base_quantity"] == 15
    assert (await client.put(f"/api/v1/admin/menu/foods/{food}", headers=admin, json={"is_available": False})).status_code == 200
    assert (await client.get("/menu/foods")).json() == []
    assert (await client.get("/menu/foods?available_only=false")).json()[0]["is_available"] is False
    assert (await client.delete(f"/api/v1/admin/menu/foods/{food}", headers=admin)).status_code == 204
    assert (await client.get(f"/menu/foods/{food}")).status_code == 404

    created = await client.post("/support/tickets", headers=owner, json={"subject": "Order query", "message": "Can you check?"})
    assert created.status_code == 201, created.text
    ticket = f"/support/tickets/{created.json()['id']}"
    assert (await client.get(ticket, headers=other)).status_code == 404
    reply = await client.put(f"{ticket}/reply", headers=admin, json={"reply": "Checking", "status": "in_progress"})
    assert reply.status_code == 200, reply.text
    assert reply.json()["resolved_at"] is None
    assert (await client.get(ticket, headers=owner)).json()["admin_reply"] == "Checking"
