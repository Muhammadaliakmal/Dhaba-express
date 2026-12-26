"""Authentication tests."""

import pytest
from httpx import AsyncClient, ASGITransport

from dhaba.backend.main import app


async def register_and_login(client: AsyncClient, username: str, email: str, password: str = "password123"):
    """Helper to register and login a user, returning the access token."""
    await client.post("/auth/register", json={
        "username": username,
        "email": email,
        "password": password,
    })
    response = await client.post("/auth/login", json={
        "username": username,
        "password": password,
    })
    assert response.status_code == 200
    return response.json()["access_token"]


class TestRegistration:
    """User registration tests."""

    @pytest.mark.asyncio
    async def test_register_success(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/auth/register", json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "password123",
            })
            assert response.status_code == 201
            data = response.json()
            assert data["username"] == "testuser"
            assert data["role"] == "customer"

    @pytest.mark.asyncio
    async def test_register_duplicate_username(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            await client.post("/auth/register", json={
                "username": "dupuser",
                "email": "dup1@example.com",
                "password": "password123",
            })
            response = await client.post("/auth/register", json={
                "username": "dupuser",
                "email": "dup2@example.com",
                "password": "password123",
            })
            assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_register_short_password(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/auth/register", json={
                "username": "shortpw",
                "email": "short@example.com",
                "password": "short",
            })
            assert response.status_code == 422


class TestLogin:
    """Login and JWT tests."""

    @pytest.mark.asyncio
    async def test_login_success(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            token = await register_and_login(client, "logintest", "login@example.com")
            assert token is not None

    @pytest.mark.asyncio
    async def test_login_wrong_password(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            await register_and_login(client, "wrongpw", "wrong@example.com")
            response = await client.post("/auth/login", json={
                "username": "wrongpw",
                "password": "wrongpassword",
            })
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/auth/login", json={
                "username": "nonexistent",
                "password": "password123",
            })
            assert response.status_code == 401


class TestProtectedRoutes:
    """Protected route access tests."""

    @pytest.mark.asyncio
    async def test_protected_without_token(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/orders")
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_protected_with_token(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            token = await register_and_login(client, "protuser", "prot@example.com")
            response = await client.get("/orders", headers={"Authorization": f"Bearer {token}"})
            assert response.status_code == 200