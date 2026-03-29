import json
import asyncio
import threading

from fastapi import FastAPI, WebSocketDisconnect
from fastapi.testclient import TestClient

from forgewatch_core.api import router as api_router_module
from forgewatch_core.api.ws.events import WSEventType
from forgewatch_core.api.ws.manager import ConnectionManager


def test_ws_endpoint_sends_heartbeat_and_updates_connection_count(monkeypatch) -> None:
    app = FastAPI()
    ws_manager = ConnectionManager()
    monkeypatch.setattr(api_router_module, "ws_manager", ws_manager)

    original_sleep = asyncio.sleep
    sleep_calls = {"count": 0}
    release_first_heartbeat = threading.Event()

    async def fake_sleep(_: int) -> None:
        sleep_calls["count"] += 1
        if sleep_calls["count"] == 1:
            while not release_first_heartbeat.is_set():
                await original_sleep(0)
            return
        if sleep_calls["count"] > 1:
            raise WebSocketDisconnect()

    monkeypatch.setattr(api_router_module.asyncio, "sleep", fake_sleep)
    app.include_router(api_router_module.api_router)

    with TestClient(app) as client:
        assert client.get("/api/v1/health").json() == {"status": "ok", "connections": 0}

        with client.websocket_connect("/api/v1/ws") as websocket:
            assert client.get("/api/v1/health").json() == {"status": "ok", "connections": 1}
            release_first_heartbeat.set()
            message = json.loads(websocket.receive_text())
            assert message == {"type": WSEventType.HEARTBEAT}

        assert client.get("/api/v1/health").json() == {"status": "ok", "connections": 0}
