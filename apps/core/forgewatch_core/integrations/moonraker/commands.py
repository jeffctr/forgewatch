"""Send control commands to Moonraker via HTTP JSON-RPC."""

from typing import Any, Optional

import httpx
import structlog

log = structlog.get_logger(__name__)

_ALLOWED_COMMANDS = {"pause", "resume", "cancel"}


def _http_url(moonraker_url: str) -> str:
    """Convert ws:// to http:// for the HTTP endpoint."""
    url = moonraker_url.replace("wss://", "https://").replace("ws://", "http://")
    # Strip /websocket suffix if present
    return url.replace("/websocket", "").rstrip("/")


class MoonrakerCommandClient:
    def __init__(self, moonraker_url: str, api_token: Optional[str] = None) -> None:
        self._base_url = _http_url(moonraker_url)
        self._headers = {"X-Api-Key": api_token} if api_token else {}

    async def pause(self) -> dict[str, Any]:
        return await self._post("/printer/print/pause")

    async def resume(self) -> dict[str, Any]:
        return await self._post("/printer/print/resume")

    async def cancel(self) -> dict[str, Any]:
        return await self._post("/printer/print/cancel")

    async def _post(self, path: str) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        log.info("Sending Moonraker command", url=url)
        async with httpx.AsyncClient(headers=self._headers, timeout=10.0) as client:
            response = await client.post(url)
            response.raise_for_status()
            return response.json()
