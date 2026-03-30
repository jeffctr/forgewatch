"""Tests for /pause, /resume, /cancel, and /snapshot command handlers."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from sqlmodel import Session, SQLModel, create_engine

import forgewatch_core.domain.alerts.models  # noqa: F401 — populate SQLModel metadata
import forgewatch_core.domain.commands.models  # noqa: F401
import forgewatch_core.domain.printers.models  # noqa: F401
from forgewatch_core.domain.printers.models import Printer, PrinterState
from forgewatch_core.integrations.telegram.handlers import TelegramHandlers
from forgewatch_core.shared.enums import ConnectionState, KlippyState, PrintState


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class FakeMessage:
    def __init__(self) -> None:
        self.texts: list[dict] = []
        self.photos: list[dict] = []

    async def reply_text(self, text: str, **kwargs) -> None:
        self.texts.append({"text": text, **kwargs})

    async def reply_photo(self, photo, **kwargs) -> None:
        self.photos.append({"photo": photo, **kwargs})


class FakeCommandService:
    def __init__(self) -> None:
        self.paused: list[str] = []
        self.resumed: list[str] = []
        self.cancelled: list[str] = []

    async def pause(self, printer_id: str, source, requested_by: str) -> None:
        self.paused.append(printer_id)

    async def resume(self, printer_id: str, source, requested_by: str) -> None:
        self.resumed.append(printer_id)

    async def cancel(self, printer_id: str, source, requested_by: str) -> None:
        self.cancelled.append(printer_id)


class FakeCommandServiceError:
    async def pause(self, *args, **kwargs) -> None:
        raise RuntimeError("printer busy")

    async def resume(self, *args, **kwargs) -> None:
        raise RuntimeError("printer busy")

    async def cancel(self, *args, **kwargs) -> None:
        raise RuntimeError("printer busy")


def _make_update(user_id: int = 1) -> SimpleNamespace:
    return SimpleNamespace(
        effective_user=SimpleNamespace(id=user_id, username="testuser"),
        message=FakeMessage(),
        callback_query=None,
    )


def _make_state(printer_id: str = "p1", print_state: PrintState = PrintState.PRINTING) -> PrinterState:
    return PrinterState(
        printer_id=printer_id,
        printer_name="voron24",
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=print_state,
    )


def _make_db_engine(printer: Printer | None = None):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    if printer is not None:
        with Session(engine) as session:
            session.add(printer)
            session.commit()
    return engine


def _handlers(state=None, commands=None, db_engine=None):
    return TelegramHandlers(
        allowed_ids=[1],
        state_store=SimpleNamespace(resolve=lambda _: state),
        command_service=commands or FakeCommandService(),
        db_engine=db_engine or _make_db_engine(),
    )


# ---------------------------------------------------------------------------
# /pause
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_pause_no_args_returns_usage() -> None:
    update = _make_update()
    await _handlers().cmd_pause(update, SimpleNamespace(args=[]))
    assert update.message.texts[0]["text"] == "Usage: /pause <name>"


@pytest.mark.asyncio
async def test_pause_unknown_printer_returns_not_found() -> None:
    update = _make_update()
    await _handlers(state=None).cmd_pause(update, SimpleNamespace(args=["unknown"]))
    assert "not found" in update.message.texts[0]["text"]


@pytest.mark.asyncio
async def test_pause_sends_command_and_replies_with_keyboard() -> None:
    commands = FakeCommandService()
    update = _make_update()
    await _handlers(state=_make_state(), commands=commands).cmd_pause(
        update, SimpleNamespace(args=["voron24"])
    )
    assert commands.paused == ["p1"]
    reply = update.message.texts[0]
    assert "Pause" in reply["text"]
    assert "reply_markup" in reply


@pytest.mark.asyncio
async def test_pause_command_error_replies_with_error_message() -> None:
    update = _make_update()
    await _handlers(state=_make_state(), commands=FakeCommandServiceError()).cmd_pause(
        update, SimpleNamespace(args=["voron24"])
    )
    assert update.message.texts[0]["text"].startswith("Error:")


# ---------------------------------------------------------------------------
# /resume
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_resume_no_args_returns_usage() -> None:
    update = _make_update()
    await _handlers().cmd_resume(update, SimpleNamespace(args=[]))
    assert update.message.texts[0]["text"] == "Usage: /resume <name>"


@pytest.mark.asyncio
async def test_resume_unknown_printer_returns_not_found() -> None:
    update = _make_update()
    await _handlers(state=None).cmd_resume(update, SimpleNamespace(args=["unknown"]))
    assert "not found" in update.message.texts[0]["text"]


@pytest.mark.asyncio
async def test_resume_sends_command_and_replies_with_keyboard() -> None:
    commands = FakeCommandService()
    update = _make_update()
    await _handlers(state=_make_state(print_state=PrintState.PAUSED), commands=commands).cmd_resume(
        update, SimpleNamespace(args=["voron24"])
    )
    assert commands.resumed == ["p1"]
    reply = update.message.texts[0]
    assert "Resume" in reply["text"]
    assert "reply_markup" in reply


@pytest.mark.asyncio
async def test_resume_command_error_replies_with_error_message() -> None:
    update = _make_update()
    await _handlers(state=_make_state(), commands=FakeCommandServiceError()).cmd_resume(
        update, SimpleNamespace(args=["voron24"])
    )
    assert update.message.texts[0]["text"].startswith("Error:")


# ---------------------------------------------------------------------------
# /cancel
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cancel_no_args_returns_usage() -> None:
    update = _make_update()
    await _handlers().cmd_cancel(update, SimpleNamespace(args=[]))
    assert update.message.texts[0]["text"] == "Usage: /cancel <name>"


@pytest.mark.asyncio
async def test_cancel_unknown_printer_returns_not_found() -> None:
    update = _make_update()
    await _handlers(state=None).cmd_cancel(update, SimpleNamespace(args=["unknown"]))
    assert "not found" in update.message.texts[0]["text"]


@pytest.mark.asyncio
async def test_cancel_shows_confirmation_keyboard() -> None:
    update = _make_update()
    await _handlers(state=_make_state()).cmd_cancel(update, SimpleNamespace(args=["voron24"]))
    reply = update.message.texts[0]
    assert "Cancel" in reply["text"]
    assert "reply_markup" in reply
    buttons = [
        btn.callback_data
        for row in reply["reply_markup"].inline_keyboard
        for btn in row
    ]
    assert any(b.startswith("cancel:") for b in buttons)
    assert any(b.startswith("noop:") for b in buttons)


# ---------------------------------------------------------------------------
# /snapshot
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_snapshot_no_args_returns_usage() -> None:
    update = _make_update()
    await _handlers().cmd_snapshot(update, SimpleNamespace(args=[]))
    assert update.message.texts[0]["text"] == "Usage: /snapshot <name>"


@pytest.mark.asyncio
async def test_snapshot_unknown_printer_returns_not_found() -> None:
    update = _make_update()
    await _handlers(state=None).cmd_snapshot(update, SimpleNamespace(args=["unknown"]))
    assert "not found" in update.message.texts[0]["text"]


@pytest.mark.asyncio
async def test_snapshot_printer_not_in_db_returns_error() -> None:
    update = _make_update()
    # state resolves but no matching Printer row in DB
    await _handlers(state=_make_state(), db_engine=_make_db_engine()).cmd_snapshot(
        update, SimpleNamespace(args=["voron24"])
    )
    assert "not found in database" in update.message.texts[0]["text"]


@pytest.mark.asyncio
async def test_snapshot_fetch_failure_replies_with_error() -> None:
    printer = Printer(id="p1", name="voron24", slug="voron24", moonraker_url="ws://voron24.local/websocket")
    engine = _make_db_engine(printer)
    update = _make_update()
    with patch(
        "forgewatch_core.integrations.telegram.handlers.fetch_snapshot",
        new=AsyncMock(return_value=None),
    ):
        await _handlers(state=_make_state(), db_engine=engine).cmd_snapshot(
            update, SimpleNamespace(args=["voron24"])
        )
    assert any("Could not fetch snapshot" in m["text"] for m in update.message.texts)


@pytest.mark.asyncio
async def test_snapshot_success_sends_photo_with_keyboard() -> None:
    printer = Printer(id="p1", name="voron24", slug="voron24", moonraker_url="ws://voron24.local/websocket")
    engine = _make_db_engine(printer)
    fake_image = b"\xff\xd8\xff"  # minimal JPEG header bytes
    update = _make_update()
    with patch(
        "forgewatch_core.integrations.telegram.handlers.fetch_snapshot",
        new=AsyncMock(return_value=fake_image),
    ):
        await _handlers(state=_make_state(), db_engine=engine).cmd_snapshot(
            update, SimpleNamespace(args=["voron24"])
        )
    assert len(update.message.photos) == 1
    photo = update.message.photos[0]
    assert photo["photo"] == fake_image
    assert "reply_markup" in photo
