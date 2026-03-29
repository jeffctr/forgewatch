"""Per-printer mute/cooldown windows."""

from datetime import UTC, datetime, timedelta
from typing import Optional


class CooldownManager:
    def __init__(self) -> None:
        # printer_id -> muted_until
        self._mutes: dict[str, datetime] = {}

    def mute(self, printer_id: str, duration_seconds: int) -> None:
        self._mutes[printer_id] = datetime.now(UTC) + timedelta(
            seconds=duration_seconds
        )

    def unmute(self, printer_id: str) -> None:
        self._mutes.pop(printer_id, None)

    def is_muted(self, printer_id: str) -> bool:
        until = self._mutes.get(printer_id)
        if until is None:
            return False
        if datetime.now(UTC) >= until:
            self._mutes.pop(printer_id, None)
            return False
        return True

    def muted_until(self, printer_id: str) -> Optional[datetime]:
        return self._mutes.get(printer_id)
