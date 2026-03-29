"""
Telegram bot adapter.
Manages PTB Application lifecycle and sends outbound alert messages.
"""

from typing import Optional

import structlog
from telegram.ext import Application, CallbackQueryHandler, CommandHandler

from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.integrations.telegram.handlers import TelegramHandlers
from forgewatch_core.shared.enums import AlertType

log = structlog.get_logger(__name__)

_ALERT_EMOJI = {
    AlertType.PRINTER_RECONNECTED: "🟢",
    AlertType.PRINTER_DISCONNECTED: "🔴",
    AlertType.KLIPPY_ERROR: "🚨",
    AlertType.KLIPPY_SHUTDOWN: "⚫",
    AlertType.PRINT_STARTED: "✅",
    AlertType.PRINT_COMPLETED: "🏁",
    AlertType.PRINT_PAUSED: "⚠️",
    AlertType.PRINT_CANCELLED: "❌",
    AlertType.STALLED_PROGRESS: "🚨",
    AlertType.TEMP_DRIFT_EXTRUDER: "🥵",
    AlertType.TEMP_DRIFT_BED: "🥵",
}


class TelegramBotAdapter:
    def __init__(
        self,
        token: str,
        allowed_user_ids: list[int],
        handlers: TelegramHandlers,
        chat_ids: list[int],
    ) -> None:
        self._token = token
        self._chat_ids = chat_ids
        self._handlers = handlers
        self._app: Optional[Application] = None

    def build(self) -> None:
        self._app = Application.builder().token(self._token).build()
        h = self._handlers
        self._app.add_handler(CommandHandler("help", h.cmd_help))
        self._app.add_handler(CommandHandler("start", h.cmd_help))
        self._app.add_handler(CommandHandler("printers", h.cmd_printers))
        self._app.add_handler(CommandHandler("status", h.cmd_status))
        self._app.add_handler(CommandHandler("pause", h.cmd_pause))
        self._app.add_handler(CommandHandler("resume", h.cmd_resume))
        self._app.add_handler(CommandHandler("cancel", h.cmd_cancel))
        self._app.add_handler(CommandHandler("snapshot", h.cmd_snapshot))
        self._app.add_handler(CallbackQueryHandler(h.callback_query))

    async def start_polling(self) -> None:
        if not self._app:
            self.build()
        log.info("Starting Telegram bot polling")
        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling(drop_pending_updates=True)

    async def stop(self) -> None:
        if self._app:
            await self._app.updater.stop()
            await self._app.stop()
            await self._app.shutdown()

    async def send_alert(self, alert: Alert) -> None:
        """Send an alert notification to all configured chat IDs."""
        if not self._app:
            return
        emoji = _ALERT_EMOJI.get(AlertType(alert.type), "📢")
        text = f"{emoji} {alert.title}\n{alert.message}"
        for chat_id in self._chat_ids:
            try:
                await self._app.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                )
            except Exception as exc:
                log.error(
                    "Failed to send Telegram alert", chat_id=chat_id, error=str(exc)
                )
