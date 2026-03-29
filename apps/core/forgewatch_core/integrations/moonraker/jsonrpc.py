"""Minimal JSON-RPC 2.0 helpers for Moonraker's websocket protocol."""

import json
from typing import Any


def build_request(method: str, params: dict | None = None, req_id: int = 1) -> str:
    payload: dict[str, Any] = {
        "jsonrpc": "2.0",
        "method": method,
        "id": req_id,
    }
    if params:
        payload["params"] = params
    return json.dumps(payload)


def parse_response(raw: str) -> dict[str, Any]:
    return json.loads(raw)


def is_notification(msg: dict) -> bool:
    """Moonraker pushes notifications without an id field."""
    return "id" not in msg and "method" in msg


def is_result(msg: dict) -> bool:
    return "id" in msg and "result" in msg


def is_error(msg: dict) -> bool:
    return "id" in msg and "error" in msg
