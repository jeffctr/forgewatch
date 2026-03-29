"""Assemble all API routes."""

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from forgewatch_core.api.rest import alerts, commands, config, printers
from forgewatch_core.api.ws.events import WSEventType
from forgewatch_core.api.ws.manager import ConnectionManager

api_router = APIRouter(prefix="/api/v1")

# REST
api_router.include_router(printers.router)
api_router.include_router(alerts.router)
api_router.include_router(commands.router)
api_router.include_router(config.router)


# WebSocket endpoint
ws_manager = ConnectionManager()


@api_router.get("/health")
async def health():
    return {"status": "ok", "connections": ws_manager.connection_count}


@api_router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        while True:
            # Keep connection alive; send heartbeat every 30s
            await asyncio.sleep(30)
            await ws.send_text(json.dumps({"type": WSEventType.HEARTBEAT}))
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
    except Exception:
        ws_manager.disconnect(ws)
