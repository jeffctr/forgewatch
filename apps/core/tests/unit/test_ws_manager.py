import json

import pytest

from forgewatch_core.api.ws.manager import ConnectionManager
from forgewatch_core.api.ws.events import WSEventType


class FakeWebSocket:
    def __init__(self, fail_on_send: bool = False) -> None:
        self.accepted = False
        self.fail_on_send = fail_on_send
        self.messages: list[str] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_text(self, payload: str) -> None:
        if self.fail_on_send:
            raise RuntimeError("socket closed")
        self.messages.append(payload)


@pytest.mark.asyncio
async def test_connect_accepts_socket_and_tracks_connection() -> None:
    manager = ConnectionManager()
    ws = FakeWebSocket()

    await manager.connect(ws)

    assert ws.accepted is True
    assert manager.connection_count == 1


@pytest.mark.asyncio
async def test_disconnect_removes_connection() -> None:
    manager = ConnectionManager()
    ws = FakeWebSocket()
    await manager.connect(ws)

    manager.disconnect(ws)

    assert manager.connection_count == 0


@pytest.mark.asyncio
async def test_broadcast_sends_event_payload_to_all_connections() -> None:
    manager = ConnectionManager()
    first = FakeWebSocket()
    second = FakeWebSocket()
    await manager.connect(first)
    await manager.connect(second)

    await manager.broadcast(
        WSEventType.COMMAND_RESULT,
        {"printer_id": "printer-1", "status": "confirmed"},
    )

    expected_payload = json.dumps(
        {
            "type": WSEventType.COMMAND_RESULT,
            "data": {"printer_id": "printer-1", "status": "confirmed"},
        }
    )
    assert first.messages == [expected_payload]
    assert second.messages == [expected_payload]


@pytest.mark.asyncio
async def test_broadcast_drops_dead_connections() -> None:
    manager = ConnectionManager()
    healthy = FakeWebSocket()
    dead = FakeWebSocket(fail_on_send=True)
    await manager.connect(healthy)
    await manager.connect(dead)

    await manager.broadcast(WSEventType.HEARTBEAT, {"ok": True})

    assert manager.connection_count == 1
    assert healthy.messages == [
        json.dumps({"type": WSEventType.HEARTBEAT, "data": {"ok": True}})
    ]
