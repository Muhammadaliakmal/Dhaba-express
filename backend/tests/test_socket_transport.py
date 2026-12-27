"""Run a real Uvicorn server and exercise the WebSocket handshake and TCP stream."""

import asyncio
import json
import socket
from contextlib import asynccontextmanager
from importlib.util import find_spec

import pytest
import uvicorn
from httpx import AsyncClient

from dhaba.backend.api import websocket
from dhaba.backend.core.config import settings
from dhaba.backend.main import app
from tests.test_audit_regressions import auth, cart, login, restaurant

pytestmark = pytest.mark.skipif(find_spec("wsproto") is None, reason="Locked wsproto transport is not installed")


async def test_wire_tracking_auth_live_update_reconnect_and_cleanup(restaurant, setup_test_database, monkeypatch):
    from wsproto import WSConnection
    from wsproto.connection import ConnectionType
    from wsproto.events import AcceptConnection, CloseConnection, RejectConnection, Request, TextMessage

    allowed_origin = "http://localhost:3000"
    monkeypatch.setattr(settings, "CORS_ORIGINS", allowed_origin)
    monkeypatch.setattr(websocket, "async_session_factory", setup_test_database)

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    address = listener.getsockname()
    server = uvicorn.Server(uvicorn.Config(app, ws="wsproto", lifespan="off", access_log=False))
    server_task = asyncio.create_task(server.serve(sockets=[listener]))

    @asynccontextmanager
    async def connect(path, token=None, origin=allowed_origin):
        reader, writer = await asyncio.open_connection(*address)
        ws = WSConnection(ConnectionType.CLIENT)
        tags = ["dhaba-orders", token] if token else []
        writer.write(ws.send(Request(target=path, host=f"{address[0]}:{address[1]}",
                                     extra_headers=[(b"origin", origin.encode())], subprotocols=tags)))
        await writer.drain()

        async def events():
            async with asyncio.timeout(12):
                while data := await reader.read(8192):
                    ws.receive_data(data)
                    for event in ws.events():
                        yield event

        stream = events()
        try:
            yield ws, writer, stream
        finally:
            await stream.aclose()
            writer.close()
            await writer.wait_closed()

    try:
        async with asyncio.timeout(8):
            while not server.started:
                if server_task.done():
                    await server_task
                    pytest.fail("Uvicorn did not start")
                await asyncio.sleep(0.01)
        address = server.servers[0].sockets[0].getsockname()
        async with AsyncClient(base_url=f"http://{address[0]}:{address[1]}", trust_env=False) as client:
            owner = (await login(client, "customer"))["access_token"]
            other = (await login(client, "other"))["access_token"]
            admin_token = (await login(client, "admin"))["access_token"]
            kitchen_token = (await login(client, "kitchen"))["access_token"]
            admin = auth(admin_token)
            staff = auth(kitchen_token)
            response = await client.post("/orders", headers=auth(owner), json=cart(restaurant[0], restaurant[1]))
            assert response.status_code == 201, response.text
            order_id = response.json()["id"]
            payment = await client.get(f"/payments/order/{order_id}", headers=auth(owner))
            assert payment.status_code == 200, payment.text
            payment_id = payment.json()["id"]
            path = f"/ws/orders/{order_id}"
            for token, origin in (
                (None, allowed_origin), (other, allowed_origin), (admin_token, allowed_origin),
                (kitchen_token, allowed_origin), (owner, "https://unexpected.example"),
            ):
                async with connect(path, token, origin) as (_, _, stream):
                    denied = await anext(stream)
                    assert isinstance(denied, RejectConnection)
                    assert denied.status_code == 403

            async with connect(path, owner) as (ws, writer, stream):
                accepted = await anext(stream)
                assert isinstance(accepted, AcceptConnection)
                assert accepted.subprotocol == "dhaba-orders"
                initial = await anext(stream)
                assert isinstance(initial, TextMessage)
                waiting = json.loads(initial.data)
                assert waiting["status"] == "waiting"
                assert waiting["preparation_block_reason"]

                cash = await client.post(f"/payments/verify/{payment_id}", headers=admin)
                assert cash.status_code == 200, cash.text
                verified = await anext(stream)
                assert isinstance(verified, TextMessage)
                assert json.loads(verified.data)["status"] == "waiting"
                assert json.loads(verified.data)["preparation_block_reason"] is None

                started = await client.post(f"/kitchen/orders/{order_id}/start", headers=staff)
                assert started.status_code == 200, started.text
                preparing = await anext(stream)
                assert isinstance(preparing, TextMessage)
                assert json.loads(preparing.data)["status"] == "preparing"

                change = await client.post(f"/orders/{order_id}/cancel", headers=auth(owner))
                assert change.status_code == 200, change.text
                update = await anext(stream)
                assert isinstance(update, TextMessage)
                assert json.loads(update.data)["status"] == "cancelled"
                writer.write(ws.send(CloseConnection(code=1000)))
                await writer.drain()
                assert isinstance(await anext(stream), CloseConnection)

            async with connect(path, owner) as (ws, writer, stream):
                assert isinstance(await anext(stream), AcceptConnection)
                assert json.loads((await anext(stream)).data)["status"] == "cancelled"
                writer.write(ws.send(TextMessage(data="unexpected client message")))
                await writer.drain()
                rejected = await anext(stream)
                assert isinstance(rejected, CloseConnection)
                assert rejected.code == 1008
    finally:
        server.should_exit = True
        try:
            await asyncio.wait_for(server_task, timeout=10)
        finally:
            listener.close()
