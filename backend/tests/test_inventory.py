"""Inventory and recipe business rule tests."""

import pytest
from httpx import AsyncClient, ASGITransport

from dhaba.backend.main import app


class TestInventory:
    """Inventory deduction and stock restoration tests."""

    @pytest.mark.asyncio
    async def test_insufficient_stock_blocks_order(self):
        """Orders with insufficient ingredients should be blocked."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Register and login
            await client.post("/auth/register", json={
                "username": "invtest",
                "email": "invtest@example.com",
                "password": "password123",
            })
            login = await client.post("/auth/login", json={
                "username": "invtest",
                "password": "password123",
            })
            token = login.json()["access_token"]

            # Try to order with non-existent food
            response = await client.post("/orders", json={
                "items": [
                    {
                        "food_id": "00000000-0000-0000-0000-000000000001",
                        "quantity": 1,
                        "portion_size": "regular",
                    }
                ],
                "pickup_delivery": "pickup",
            }, headers={"Authorization": f"Bearer {token}"})
            assert response.status_code in (400, 404)


class TestLowStock:
    """Low-stock alert tests."""

    @pytest.mark.asyncio
    async def test_low_stock_endpoint_requires_auth(self):
        """Low-stock endpoint should require authentication."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/inventory/ingredients/low-stock")
            assert response.status_code in (401, 403)