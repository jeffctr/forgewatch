"""
Simple asyncio pub/sub event bus.
Topics are plain strings. Handlers are async callables.
"""

import asyncio
from collections import defaultdict
from typing import Any, Awaitable, Callable

import structlog

log = structlog.get_logger(__name__)

Handler = Callable[..., Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, topic: str, handler: Handler) -> None:
        self._handlers[topic].append(handler)

    def unsubscribe(self, topic: str, handler: Handler) -> None:
        self._handlers[topic] = [h for h in self._handlers[topic] if h is not handler]

    async def publish(self, topic: str, **kwargs: Any) -> None:
        handlers = self._handlers.get(topic, [])
        if not handlers:
            return
        await asyncio.gather(
            *(self._call(h, **kwargs) for h in handlers),
            return_exceptions=True,
        )

    async def _call(self, handler: Handler, **kwargs: Any) -> None:
        try:
            await handler(**kwargs)
        except Exception as exc:
            log.error("Event handler error", handler=repr(handler), error=str(exc))


# Well-known topic names
class Topics:
    PRINTER_STATE_UPDATED = "printer.state.updated"
    PRINTER_CONNECTED = "printer.connected"
    PRINTER_DISCONNECTED = "printer.disconnected"
    ALERT_CREATED = "alert.created"
    ALERT_UPDATED = "alert.updated"
    COMMAND_RESULT = "command.result"
    SNAPSHOT_CAPTURED = "snapshot.captured"
