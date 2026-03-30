"""Tests for Telegram keyboard wiring and /status multi-message behavior."""

from types import SimpleNamespace

import pytest
from sqlmodel import SQLModel, create_engine

import forgewatch_core.domain.alerts.models  # noqa: F401 — populate SQLModel metadata
import forgewatch_core.domain.commands.models  # noqa: F401
import forgewatch_core.domain.printers.models  # noqa: F401
from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.integrations.telegram.handlers import TelegramHandlers
from forgewatch_core.integrations.telegram.keyboards import printer_action_keyboard
from forgewatch_core.shared.enums import ConnectionState, KlippyState, PrintState


def _make_db_engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    return engine


# ---------------------------------------------------------------------------
# printer_action_keyboard — wiring only (action logic tested in test_printer_actions.py)
# ---------------------------------------------------------------------------


def _callback_data(keyboard) -> list[str]:
    return [btn.callback_data for row in keyboard.inline_keyboard for btn in row]


def _button_texts(keyboard) -> list[str]:
    return [btn.text for row in keyboard.inline_keyboard for btn in row]


def test_keyboard_embeds_printer_id_in_callback_data() -> None:
    kb = printer_action_keyboard("my-printer-uuid", PrintState.PRINTING)
    for data in _callback_data(kb):
        assert data.endswith(":my-printer-uuid"), f"Expected printer_id in '{data}'"


def test_keyboard_callback_data_format_is_action_colon_id() -> None:
    kb = printer_action_keyboard("p1", PrintState.PAUSED)
    for data in _callback_data(kb):
        action, printer_id = data.split(":", 1)
        assert action, "action part must not be empty"
        assert printer_id == "p1"


# ---------------------------------------------------------------------------
# cmd_status — multi-message behaviour
# ---------------------------------------------------------------------------


class FakeMessage:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def reply_text(self, text: str, **kwargs) -> None:
        self.calls.append({"text": text, **kwargs})


def _make_update(user_id: int = 1) -> SimpleNamespace:
    return SimpleNamespace(
        effective_user=SimpleNamespace(id=user_id, username=None),
        message=FakeMessage(),
        callback_query=None,
    )


def _make_state(printer_id: str, name: str, print_state: PrintState) -> PrinterState:
    return PrinterState(
        printer_id=printer_id,
        printer_name=name,
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=print_state,
    )


@pytest.mark.asyncio
async def test_cmd_status_no_args_sends_one_message_per_printer() -> None:
    states = {
        "p1": _make_state("p1", "voron24", PrintState.STANDBY),
        "p2": _make_state("p2", "voron02", PrintState.PRINTING),
    }
    handlers = TelegramHandlers(
        allowed_ids=[1],
        state_store=SimpleNamespace(get_all=lambda: states),
        command_service=SimpleNamespace(),
        db_engine=_make_db_engine(),
    )
    update = _make_update()

    await handlers.cmd_status(update, SimpleNamespace(args=[]))

    # summary + one message per printer
    assert len(update.message.calls) == 3
    summary = update.message.calls[0]["text"]
    assert "Total: 2" in summary
    assert "Printing: 1" in summary


@pytest.mark.asyncio
async def test_cmd_status_no_args_each_printer_message_has_keyboard() -> None:
    states = {
        "p1": _make_state("p1", "voron24", PrintState.PRINTING),
        "p2": _make_state("p2", "voron02", PrintState.PAUSED),
    }
    handlers = TelegramHandlers(
        allowed_ids=[1],
        state_store=SimpleNamespace(get_all=lambda: states),
        command_service=SimpleNamespace(),
        db_engine=_make_db_engine(),
    )
    update = _make_update()

    await handlers.cmd_status(update, SimpleNamespace(args=[]))

    printer_msgs = update.message.calls[1:]  # skip summary
    for msg in printer_msgs:
        assert "reply_markup" in msg, "Each printer message must include a keyboard"


@pytest.mark.asyncio
async def test_cmd_status_no_args_printing_keyboard_has_pause_cancel() -> None:
    states = {"p1": _make_state("p1", "voron24", PrintState.PRINTING)}
    handlers = TelegramHandlers(
        allowed_ids=[1],
        state_store=SimpleNamespace(get_all=lambda: states),
        command_service=SimpleNamespace(),
        db_engine=_make_db_engine(),
    )
    update = _make_update()

    await handlers.cmd_status(update, SimpleNamespace(args=[]))

    kb = update.message.calls[1]["reply_markup"]
    texts = _button_texts(kb)
    assert "⏸ Pause" in texts
    assert "⏹ Cancel" in texts
    assert "▶ Resume" not in texts


@pytest.mark.asyncio
async def test_cmd_status_no_args_paused_keyboard_has_resume() -> None:
    states = {"p1": _make_state("p1", "voron24", PrintState.PAUSED)}
    handlers = TelegramHandlers(
        allowed_ids=[1],
        state_store=SimpleNamespace(get_all=lambda: states),
        command_service=SimpleNamespace(),
        db_engine=_make_db_engine(),
    )
    update = _make_update()

    await handlers.cmd_status(update, SimpleNamespace(args=[]))

    kb = update.message.calls[1]["reply_markup"]
    texts = _button_texts(kb)
    assert "▶ Resume" in texts
    assert "⏸ Pause" not in texts


@pytest.mark.asyncio
async def test_cmd_status_named_printer_has_state_aware_keyboard() -> None:
    state = _make_state("p1", "voron24", PrintState.PRINTING)
    handlers = TelegramHandlers(
        allowed_ids=[1],
        state_store=SimpleNamespace(resolve=lambda _: state),
        command_service=SimpleNamespace(),
        db_engine=_make_db_engine(),
    )
    update = _make_update()

    await handlers.cmd_status(update, SimpleNamespace(args=["voron24"]))

    assert len(update.message.calls) == 1
    kb = update.message.calls[0]["reply_markup"]
    texts = _button_texts(kb)
    assert "⏸ Pause" in texts
    assert "▶ Resume" not in texts
