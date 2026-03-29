from types import SimpleNamespace

import pytest

from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.integrations.telegram.bot import TelegramBotAdapter
from forgewatch_core.shared.enums import AlertSeverity, AlertStatus, AlertType


class FakeBot:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def send_message(self, **kwargs) -> None:
        self.calls.append(kwargs)


@pytest.mark.asyncio
async def test_send_alert_does_not_use_markdown_for_filenames_with_underscores() -> None:
    adapter = TelegramBotAdapter(
        token="token",
        allowed_user_ids=[1],
        handlers=SimpleNamespace(),
        chat_ids=[123],
    )
    fake_bot = FakeBot()
    adapter._app = SimpleNamespace(bot=fake_bot)

    alert = Alert(
        id="alert-1",
        printer_id="printer-1",
        type=AlertType.PRINT_CANCELLED,
        severity=AlertSeverity.WARNING,
        title="Print cancelled",
        message="Print cancelled on voron02: Retainer_Bracket_0.2mm_PLA.gcode.",
        fingerprint="printer-1:print_cancelled",
        status=AlertStatus.ACTIVE,
    )

    await adapter.send_alert(alert)

    assert fake_bot.calls == [
        {
            "chat_id": 123,
            "text": "❌ Print cancelled\nPrint cancelled on voron02: Retainer_Bracket_0.2mm_PLA.gcode.",
        }
    ]


@pytest.mark.asyncio
async def test_send_alert_uses_completed_emoji() -> None:
    adapter = TelegramBotAdapter(
        token="token",
        allowed_user_ids=[1],
        handlers=SimpleNamespace(),
        chat_ids=[123],
    )
    fake_bot = FakeBot()
    adapter._app = SimpleNamespace(bot=fake_bot)

    alert = Alert(
        id="alert-1",
        printer_id="printer-1",
        type=AlertType.PRINT_COMPLETED,
        severity=AlertSeverity.INFO,
        title="Print completed",
        message="Print completed on *voron24*: cube.gcode.",
        fingerprint="printer-1:print_completed",
        status=AlertStatus.ACTIVE,
    )

    await adapter.send_alert(alert)

    assert fake_bot.calls == [
        {
            "chat_id": 123,
            "text": "🏁 Print completed\nPrint completed on *voron24*: cube.gcode.",
        }
    ]
