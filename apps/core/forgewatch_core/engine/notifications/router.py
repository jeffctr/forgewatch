"""
Notification Router: receives an Alert and fans it out to
all registered channels (Telegram, WebSocket, etc.).
Respects per-printer cooldowns/mutes.
"""

from typing import Awaitable, Callable

import structlog

from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.engine.notifications.cooldowns import CooldownManager

log = structlog.get_logger(__name__)

NotificationChannel = Callable[[Alert], Awaitable[None]]


class NotificationRouter:
    def __init__(self, cooldowns: CooldownManager) -> None:
        self._cooldowns = cooldowns
        self._channels: list[NotificationChannel] = []

    def register_channel(self, channel: NotificationChannel) -> None:
        self._channels.append(channel)

    async def dispatch(self, alert: Alert) -> None:
        if self._cooldowns.is_muted(alert.printer_id):
            log.info(
                "Alert suppressed (muted)", printer_id=alert.printer_id, type=alert.type
            )
            return

        log.info(
            "Dispatching alert",
            type=alert.type,
            printer_id=alert.printer_id,
            severity=alert.severity,
        )
        for channel in self._channels:
            try:
                await channel(alert)
            except Exception as exc:
                log.error(
                    "Notification channel error", channel=repr(channel), error=str(exc)
                )
