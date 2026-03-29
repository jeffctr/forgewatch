"""
Async Moonraker websocket client with automatic reconnection.
One instance per printer. Dispatches parsed state updates via a callback.
"""

import asyncio
import json
import itertools
from typing import Awaitable, Callable, Optional
from urllib.parse import urlparse, urlunparse

import structlog
import websockets
from websockets.exceptions import ConnectionClosed, WebSocketException

from forgewatch_core.integrations.moonraker import jsonrpc
from forgewatch_core.integrations.moonraker.parser import (
    PrinterStateUpdate,
    parse_status_update,
)
from forgewatch_core.shared.enums import ConnectionState

log = structlog.get_logger(__name__)

SUBSCRIBE_OBJECTS = {
    "webhooks": None,
    "print_stats": None,
    "virtual_sdcard": None,
    "extruder": None,
    "heater_bed": None,
    "toolhead": None,
    "fan": None,
    "pause_resume": None,
}

_RECONNECT_DELAYS = [1, 2, 5, 10, 30, 60]  # seconds


def _ws_url(moonraker_url: str) -> str:
    """Normalise http(s):// or ws(s):// to a websocket URL."""
    parsed = urlparse(moonraker_url)
    scheme = "wss" if parsed.scheme in ("https", "wss") else "ws"
    return urlunparse(parsed._replace(scheme=scheme, path="/websocket"))


class MoonrakerClient:
    def __init__(
        self,
        printer_id: str,
        moonraker_url: str,
        on_state_update: Callable[[PrinterStateUpdate], Awaitable[None]],
        on_connection_change: Callable[[str, ConnectionState], Awaitable[None]],
        api_token: Optional[str] = None,
    ) -> None:
        self.printer_id = printer_id
        self._ws_url = _ws_url(moonraker_url)
        self._api_token = api_token
        self._on_state_update = on_state_update
        self._on_connection_change = on_connection_change
        self._running = False
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._req_counter = itertools.count(1)

    async def start(self) -> None:
        self._running = True
        asyncio.create_task(self._connect_loop())

    async def stop(self) -> None:
        self._running = False
        if self._ws:
            await self._ws.close()

    async def send_raw(self, payload: dict) -> None:
        if self._ws:
            await self._ws.send(json.dumps(payload))

    async def _connect_loop(self) -> None:
        delay_iter = iter(_RECONNECT_DELAYS)
        delay = 1

        while self._running:
            try:
                await self._on_connection_change(
                    self.printer_id, ConnectionState.CONNECTING
                )
                log.info(
                    "Connecting to Moonraker",
                    printer_id=self.printer_id,
                    url=self._ws_url,
                )
                async with websockets.connect(self._ws_url) as ws:
                    self._ws = ws
                    delay_iter = iter(_RECONNECT_DELAYS)  # reset backoff on success
                    await self._on_connection_change(
                        self.printer_id, ConnectionState.CONNECTED
                    )
                    await self._subscribe(ws)
                    await self._listen(ws)
            except (ConnectionClosed, WebSocketException, OSError) as exc:
                log.warning(
                    "Moonraker connection lost",
                    printer_id=self.printer_id,
                    error=str(exc),
                )
            except Exception as exc:
                log.error(
                    "Unexpected Moonraker error",
                    printer_id=self.printer_id,
                    error=str(exc),
                )
            finally:
                self._ws = None

            if not self._running:
                break

            await self._on_connection_change(
                self.printer_id, ConnectionState.RECONNECTING
            )
            delay = next(delay_iter, _RECONNECT_DELAYS[-1])
            log.info("Reconnecting", printer_id=self.printer_id, delay=delay)
            await asyncio.sleep(delay)

        await self._on_connection_change(self.printer_id, ConnectionState.DISCONNECTED)

    async def _subscribe(self, ws: websockets.WebSocketClientProtocol) -> None:
        req_id = next(self._req_counter)
        msg = jsonrpc.build_request(
            "printer.objects.subscribe",
            params={"objects": SUBSCRIBE_OBJECTS},
            req_id=req_id,
        )
        await ws.send(msg)

    async def _listen(self, ws: websockets.WebSocketClientProtocol) -> None:
        async for raw in ws:
            try:
                msg = jsonrpc.parse_response(raw)
            except json.JSONDecodeError:
                continue

            if jsonrpc.is_notification(msg):
                await self._handle_notification(msg)
            elif jsonrpc.is_result(msg):
                # Handle initial subscribe result (contains full status snapshot)
                result = msg.get("result", {})
                if status := result.get("status"):
                    update = parse_status_update(self.printer_id, status)
                    await self._on_state_update(update)

    async def _handle_notification(self, msg: dict) -> None:
        method = msg.get("method", "")
        params = msg.get("params", {})

        if method == "notify_status_update":
            # params is [status_dict, timestamp]
            if params and isinstance(params, list):
                status = params[0]
                update = parse_status_update(self.printer_id, status)
                await self._on_state_update(update)

        elif method == "notify_klippy_ready":
            update = PrinterStateUpdate(
                printer_id=self.printer_id, klippy_state="ready"
            )
            await self._on_state_update(update)

        elif method in ("notify_klippy_shutdown", "notify_klippy_disconnected"):
            state = "shutdown" if "shutdown" in method else "disconnected"
            update = PrinterStateUpdate(printer_id=self.printer_id, klippy_state=state)
            await self._on_state_update(update)
