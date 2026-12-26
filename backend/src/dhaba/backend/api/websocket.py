"""Customer order status from committed database state."""

import asyncio
from uuid import UUID

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from dhaba.backend.core.config import settings
from dhaba.backend.core.database import async_session_factory
from dhaba.backend.core.security import get_token_user
from dhaba.backend.services.order import OrderService

router = APIRouter(prefix="/ws", tags=["websocket"])


@router.websocket("/orders/{order_id}")
async def websocket_order_tracking(websocket: WebSocket, order_id: UUID):
    protocols = websocket.scope.get("subprotocols", [])
    browser_protocol = len(protocols) == 2 and protocols[0] == "dhaba-orders"
    token = protocols[1] if browser_protocol else websocket.cookies.get("access_token")
    if not token and settings.WS_ALLOW_QUERY_TOKEN:
        token = websocket.query_params.get("token")
    origin = websocket.headers.get("origin")
    if not token or (origin and origin not in settings.cors_origins):
        await websocket.close(code=1008)
        return

    async def status_snapshot():
        async with async_session_factory() as db:
            user = await get_token_user(db, token)
            if user.role != "customer":
                raise HTTPException(status_code=403)
            order = await OrderService(db).get_order(order_id, user.id)
            return {
                "order_id": str(order.id), "status": order.status,
                "updated_at": order.updated_at.isoformat(),
            }

    try:
        previous = await status_snapshot()
        await websocket.accept(subprotocol="dhaba-orders" if browser_protocol else None)
        await websocket.send_json(previous)
        while True:
            try:
                event = await asyncio.wait_for(websocket.receive(), timeout=2)
            except TimeoutError:
                latest = await status_snapshot()
                if latest != previous:
                    await websocket.send_json(latest)
                    previous = latest
                continue
            if event["type"] == "websocket.disconnect":
                return
            await websocket.close(code=1008)
            return
    except HTTPException:
        await websocket.close(code=1008)
    except WebSocketDisconnect:
        return
