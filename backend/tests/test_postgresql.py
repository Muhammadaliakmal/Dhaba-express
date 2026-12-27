"""Acceptance cases that require PostgreSQL transactions and migrated DDL."""

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import CheckConstraint, func, inspect, select

from dhaba.backend.core.database import Base
from dhaba.backend.models import AuditLog, Order
from tests.conftest import migration_config
from tests.test_audit_regressions import auth, cart, login, restaurant, stock

pytestmark = [
    pytest.mark.postgresql,
    pytest.mark.skipif(not os.environ.get("DHABA_TEST_DATABASE_URL"), reason="Dedicated PostgreSQL TEST_DATABASE_URL unavailable"),
]


async def test_competing_orders_cannot_oversell(client, restaurant, setup_test_database):
    food, option, ingredient = restaurant
    headers = [auth((await login(client, user))["access_token"]) for user in ("customer", "other")]
    responses = await asyncio.gather(*(
        client.post("/api/v1/orders", headers=header, json=cart(food, option, 4))
        for header in headers
    ))
    assert sorted(response.status_code for response in responses) == [201, 400]
    assert await stock(setup_test_database, ingredient) == 32

    winner = next(index for index, response in enumerate(responses) if response.status_code == 201)
    order = responses[winner].json()["id"]
    cancellations = await asyncio.gather(*(
        client.post(f"/api/v1/orders/{order}/cancel", headers=headers[winner]) for _ in range(2)
    ))
    assert all(response.status_code == 200 for response in cancellations)
    assert all(response.json()["ingredients_restored"] is True for response in cancellations)
    assert await stock(setup_test_database, ingredient) == 100

    same_checkout = {**headers[winner], "Idempotency-Key": str(uuid4())}
    first, replay = await asyncio.gather(*(
        client.post("/api/v1/orders", headers=same_checkout, json=cart(food, option, 4)) for _ in range(2)
    ))
    assert first.status_code == replay.status_code == 201, (first.text, replay.text)
    assert first.json()["id"] == replay.json()["id"]
    assert await stock(setup_test_database, ingredient) == 32


async def test_competing_kitchen_workers_observe_queue_and_capacity(client, restaurant, setup_test_database):
    food, option, _ = restaurant
    owner = auth((await login(client, "customer"))["access_token"])
    staff = auth((await login(client, "kitchen"))["access_token"])
    order_ids = []
    for index in range(3):
        response = await client.post("/api/v1/orders", headers=owner, json=cart(food, option, 1, method="pickup"))
        assert response.status_code == 201, response.text
        order_id = response.json()["id"]
        async with setup_test_database.begin() as db:
            order = await db.get(Order, UUID(order_id))
            order.confirmed_at = datetime.now(timezone.utc) + timedelta(seconds=index)
        order_ids.append(order_id)

    async def start(index):
        return await client.post(f"/api/v1/kitchen/orders/{order_ids[index]}/start", headers=staff)

    same_order = await asyncio.gather(start(0), start(0))
    assert sorted(response.status_code for response in same_order) == [200, 400]
    second, third = await asyncio.gather(start(1), start(2))
    assert (second.status_code, third.status_code) == (200, 409)
    async with setup_test_database() as db:
        persisted = {str(order.id): order.status for order in await db.scalars(select(Order))}
    assert persisted == dict(zip(order_ids, ["preparing", "preparing", "waiting"], strict=True))


async def test_migration_catalog_and_empty_schema_round_trip(setup_test_database):
    def check_tables(connection):
        inspector = inspect(connection)
        assert set(inspector.get_table_names()) == {*Base.metadata.tables, "alembic_version"}
        for name, table in Base.metadata.tables.items():
            assert {column["name"]: column["nullable"] for column in inspector.get_columns(name)} == {
                column.name: column.nullable for column in table.columns
            }, name
            assert tuple(inspector.get_pk_constraint(name)["constrained_columns"]) == tuple(table.primary_key.columns.keys()), name
            actual_fks = {(tuple(fk["constrained_columns"]), fk["referred_table"]) for fk in inspector.get_foreign_keys(name)}
            expected_fks = {(tuple(fk.column_keys), fk.referred_table.name) for fk in table.foreign_key_constraints}
            assert actual_fks == expected_fks, name
            checks = {check["name"] for check in inspector.get_check_constraints(name)}
            assert {constraint.name for constraint in table.constraints if isinstance(constraint, CheckConstraint)} <= checks, name

        assert "ix_orders_status" in {index["name"] for index in inspector.get_indexes("orders")}
        assert "check_valid_status" in {check["name"] for check in inspector.get_check_constraints("orders")}
        assert "ck_payments_receipt_details" in {check["name"] for check in inspector.get_check_constraints("payments")}

    def check_catalog(connection):
        version = connection.exec_driver_sql("SHOW server_version").scalar_one()
        print(f"PostgreSQL server version: {version}")
        config = migration_config(connection)
        head = ScriptDirectory.from_config(config).get_current_head()
        check_tables(connection)
        assert connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == head
        command.downgrade(config, "base")
        assert set(inspect(connection).get_table_names()) <= {"alembic_version"}
        command.upgrade(config, "head")
        check_tables(connection)
        assert connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == head

    async with setup_test_database.begin() as db:
        connection = await db.connection()
        await connection.run_sync(check_catalog)


async def test_concurrent_receipt_reconciliation_records_cash_once(client, restaurant, setup_test_database):
    food, option, _ = restaurant
    owner = auth((await login(client, "customer"))["access_token"])
    admin = auth((await login(client, "admin"))["access_token"])
    response = await client.post("/orders", headers=owner, json=cart(food, option, 1))
    assert response.status_code == 201, response.text
    order = response.json()
    payload = {"order_id": order["id"], "amount_cents": order["total_cents"],
               "received_at": datetime.now(timezone.utc).isoformat()}
    first, duplicate = await asyncio.gather(*(
        client.post("/payments/reconcile", headers=admin, json=payload) for _ in range(2)
    ))
    assert first.status_code == duplicate.status_code == 200, (first.text, duplicate.text)
    assert first.json() == duplicate.json()

    another = await client.post("/orders", headers=owner, json=cart(food, option, 1))
    assert another.status_code == 201, another.text
    receipt_time = datetime.now(timezone.utc)
    submissions = [{"order_id": another.json()["id"], "amount_cents": another.json()["total_cents"],
                    "received_at": (receipt_time - timedelta(seconds=seconds)).isoformat()} for seconds in (0, 1)]
    first_conflict, second_conflict = await asyncio.gather(*(
        client.post("/payments/reconcile", headers=admin, json=submission) for submission in submissions
    ))
    assert sorted(response.status_code for response in (first_conflict, second_conflict)) == [200, 409]
    async with setup_test_database() as db:
        matches = await db.scalars(select(AuditLog.target_id).where(AuditLog.action == "cash_reconciled"))
        targets = list(matches)
        assert len(targets) == len(set(targets)) == 2
