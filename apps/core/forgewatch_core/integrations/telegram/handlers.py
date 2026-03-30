"""
Telegram command and callback handlers.
Injected with printer state store and command service at startup.
"""

from typing import TYPE_CHECKING, Optional

import structlog
from telegram import Update
from telegram.ext import ContextTypes

from forgewatch_core.integrations.telegram.auth import get_user_label, is_allowed
from forgewatch_core.integrations.telegram.keyboards import (
    confirm_cancel_keyboard,
    printer_action_keyboard,
)

from sqlmodel import Session
from sqlalchemy import Engine

from forgewatch_core.persistence.repositories.alerts import AlertRepository
from forgewatch_core.domain.printers.models import Printer
from forgewatch_core.integrations.moonraker.webcam import fetch_snapshot
from forgewatch_core.shared.enums import ConnectionState, KlippyState, PrintState

if TYPE_CHECKING:
    from forgewatch_core.domain.printers.models import PrinterState
    from forgewatch_core.domain.printers.service import PrinterStateStore
    from forgewatch_core.domain.commands.service import CommandService

log = structlog.get_logger(__name__)


def _display_name(state) -> str:
    return state.printer_name or state.printer_id


def _status_emoji(state) -> str:
    if (
        state.connection_state == ConnectionState.DISCONNECTED
        or state.klippy_state in {KlippyState.ERROR, KlippyState.SHUTDOWN, KlippyState.DISCONNECTED}
    ):
        return "🔴"
    if state.print_state == PrintState.PAUSED:
        return "⏸️"
    if state.print_state == PrintState.PRINTING:
        return "🖨️"
    if (
        state.connection_state in {ConnectionState.CONNECTING, ConnectionState.RECONNECTING}
        or state.klippy_state == KlippyState.STARTUP
    ):
        return "⚠️"
    return "🟢"


def _fmt_state(state) -> str:
    name = _display_name(state)
    lines = [
        f"{_status_emoji(state)} *{name}*",
        f"  Connection: `{state.connection_state}`",
        f"  Klippy: `{state.klippy_state}`",
        f"  Print: `{state.print_state}`",
    ]
    if state.current_file:
        lines.append(f"  File: `{state.current_file}`")
    if state.print_state == PrintState.PRINTING:
        lines.append(f"  Progress: `{state.progress:.0%}`")
    lines.append(f"  Extruder: `{state.extruder_temp:.1f}°C` / `{state.extruder_target:.1f}°C`")
    lines.append(f"  Bed: `{state.bed_temp:.1f}°C` / `{state.bed_target:.1f}°C`")
    return "\n".join(lines)


def _fmt_status_summary(states: list, alert_count: int) -> str:
    total = len(states)
    printing = sum(1 for state in states if state.print_state == PrintState.PRINTING)
    idle = total - printing
    return f"Total: {total} | Printing: {printing} | Idle: {idle} | Alerts: {alert_count}"


def _fmt_status_overview(states: list, alert_count: int) -> str:
    summary = _fmt_status_summary(states, alert_count)
    parts = [_fmt_state(state) for state in states]
    return f"{summary}\n\n" + "\n\n".join(parts)


class TelegramHandlers:
    def __init__(
        self,
        allowed_ids: list[int],
        state_store: "PrinterStateStore",
        command_service: "CommandService",
        db_engine: Engine,
    ) -> None:
        self._allowed = allowed_ids
        self._store = state_store
        self._commands = command_service
        self._engine = db_engine

    def _check_auth(self, update: Update) -> bool:
        if not is_allowed(update, self._allowed):
            log.warning("Unauthorized Telegram user", user=get_user_label(update))
            return False
        return True

    def _resolve(self, identifier: str) -> Optional["PrinterState"]:
        """Resolve a name or ID to a PrinterState."""
        return self._store.resolve(identifier)

    def _active_alert_count(self) -> int:
        with Session(self._engine) as session:
            return len(AlertRepository(session).list_active())

    async def cmd_help(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_auth(update):
            return
        await update.message.reply_text(
            "*ForgeWatch Commands*\n"
            "/printers — list all printers\n"
            "/status — status of all printers\n"
            "/status <name> — status of one printer\n"
            "/pause <name> — pause a print\n"
            "/resume <name> — resume a print\n"
            "/cancel <name> — cancel a print (with confirmation)\n"
            "/snapshot <name> — get latest snapshot\n"
            "/help — show this message",
            parse_mode="Markdown",
        )

    async def cmd_printers(
        self, update: Update, ctx: ContextTypes.DEFAULT_TYPE
    ) -> None:
        if not self._check_auth(update):
            return
        states = self._store.get_all()
        if not states:
            await update.message.reply_text("No printers registered.")
            return
        lines = [
            f"• *{_display_name(s)}* — `{s.connection_state}`" for s in states.values()
        ]
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def cmd_status(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_auth(update):
            return
        args = ctx.args or []
        if args:
            state = self._resolve(args[0])
            if state is None:
                await update.message.reply_text(f"Printer `{args[0]}` not found.")
                return
            keyboard = printer_action_keyboard(state.printer_id, state.print_state)
            await update.message.reply_text(
                _fmt_state(state),
                parse_mode="Markdown",
                reply_markup=keyboard,
            )
        else:
            states = self._store.get_all()
            if not states:
                await update.message.reply_text("No printers registered.")
                return
            state_list = list(states.values())
            summary = _fmt_status_summary(state_list, self._active_alert_count())
            await update.message.reply_text(summary)
            for state in state_list:
                keyboard = printer_action_keyboard(state.printer_id, state.print_state)
                await update.message.reply_text(
                    _fmt_state(state),
                    parse_mode="Markdown",
                    reply_markup=keyboard,
                )

    async def cmd_pause(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_auth(update):
            return
        args = ctx.args or []
        if not args:
            await update.message.reply_text("Usage: /pause <name>")
            return
        state = self._resolve(args[0])
        if state is None:
            await update.message.reply_text(f"Printer `{args[0]}` not found.")
            return
        try:
            from forgewatch_core.shared.enums import CommandSource

            await self._commands.pause(
                state.printer_id,
                source=CommandSource.TELEGRAM,
                requested_by=get_user_label(update),
            )
            await update.message.reply_text(
                f"⏸ Pause command sent to *{_display_name(state)}*.",
                parse_mode="Markdown",
                reply_markup=printer_action_keyboard(state.printer_id, state.print_state),
            )
        except Exception as exc:
            await update.message.reply_text(f"Error: {exc}")

    async def cmd_resume(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_auth(update):
            return
        args = ctx.args or []
        if not args:
            await update.message.reply_text("Usage: /resume <name>")
            return
        state = self._resolve(args[0])
        if state is None:
            await update.message.reply_text(f"Printer `{args[0]}` not found.")
            return
        try:
            from forgewatch_core.shared.enums import CommandSource

            await self._commands.resume(
                state.printer_id,
                source=CommandSource.TELEGRAM,
                requested_by=get_user_label(update),
            )
            await update.message.reply_text(
                f"▶ Resume command sent to *{_display_name(state)}*.",
                parse_mode="Markdown",
                reply_markup=printer_action_keyboard(state.printer_id, state.print_state),
            )
        except Exception as exc:
            await update.message.reply_text(f"Error: {exc}")

    async def cmd_cancel(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_auth(update):
            return
        args = ctx.args or []
        if not args:
            await update.message.reply_text("Usage: /cancel <name>")
            return
        state = self._resolve(args[0])
        if state is None:
            await update.message.reply_text(f"Printer `{args[0]}` not found.")
            return
        await update.message.reply_text(
            f"Cancel print on *{_display_name(state)}*?",
            parse_mode="Markdown",
            reply_markup=confirm_cancel_keyboard(state.printer_id),
        )

    async def cmd_snapshot(
        self, update: Update, ctx: ContextTypes.DEFAULT_TYPE
    ) -> None:
        if not self._check_auth(update):
            return
        args = ctx.args or []
        if not args:
            await update.message.reply_text("Usage: /snapshot <name>")
            return
        state = self._resolve(args[0])
        if state is None:
            await update.message.reply_text(f"Printer `{args[0]}` not found.")
            return

        with Session(self._engine) as session:
            printer = session.get(Printer, state.printer_id)

        if printer is None:
            await update.message.reply_text("Printer not found in database.")
            return

        await update.message.reply_text(
            f"Fetching snapshot from *{_display_name(state)}*…", parse_mode="Markdown"
        )
        image = await fetch_snapshot(
            snapshot_url=printer.webcam_snapshot_url,
            moonraker_url=printer.moonraker_url,
            api_token=printer.api_token,
        )
        if image is None:
            await update.message.reply_text(
                f"Could not fetch snapshot from *{_display_name(state)}*.",
                parse_mode="Markdown",
            )
            return
        await update.message.reply_photo(
            photo=image,
            caption=f"*{_display_name(state)}*",
            parse_mode="Markdown",
            reply_markup=printer_action_keyboard(state.printer_id, state.print_state),
        )

    async def callback_query(
        self, update: Update, ctx: ContextTypes.DEFAULT_TYPE
    ) -> None:
        query = update.callback_query
        await query.answer()
        if not is_allowed(update, self._allowed):
            return

        data = query.data or ""
        parts = data.split(":", 1)
        if len(parts) != 2:
            return

        action, printer_id = parts
        from forgewatch_core.shared.enums import CommandSource

        user = get_user_label(update)
        state = self._store.get(printer_id)
        name = _display_name(state) if state else printer_id

        def _keyboard():
            return printer_action_keyboard(printer_id, state.print_state if state else None)

        try:
            if action == "pause":
                await self._commands.pause(printer_id, CommandSource.TELEGRAM, user)
                state = self._store.get(printer_id)
                await query.edit_message_text(
                    f"⏸ Paused *{name}*.", parse_mode="Markdown", reply_markup=_keyboard()
                )
            elif action == "resume":
                await self._commands.resume(printer_id, CommandSource.TELEGRAM, user)
                state = self._store.get(printer_id)
                await query.edit_message_text(
                    f"▶ Resumed *{name}*.", parse_mode="Markdown", reply_markup=_keyboard()
                )
            elif action == "cancel_confirm":
                await query.edit_message_reply_markup(
                    reply_markup=confirm_cancel_keyboard(printer_id)
                )
            elif action == "cancel":
                await self._commands.cancel(printer_id, CommandSource.TELEGRAM, user)
                state = self._store.get(printer_id)
                await query.edit_message_text(
                    f"⏹ Cancelled print on *{name}*.", parse_mode="Markdown", reply_markup=_keyboard()
                )
            elif action == "noop":
                state = self._store.get(printer_id)
                if state:
                    await query.edit_message_text(
                        _fmt_state(state), parse_mode="Markdown", reply_markup=_keyboard()
                    )
                else:
                    await query.edit_message_text("Action cancelled.")
            elif action == "status":
                state = self._store.get(printer_id)
                if state is None:
                    await query.answer("Printer not found.", show_alert=True)
                    return
                await query.message.reply_text(
                    _fmt_state(state), parse_mode="Markdown", reply_markup=_keyboard()
                )
            elif action == "snapshot":
                with Session(self._engine) as session:
                    printer = session.get(Printer, printer_id)
                if printer is None:
                    await query.answer("Printer not found in database.", show_alert=True)
                    return
                image = await fetch_snapshot(
                    snapshot_url=printer.webcam_snapshot_url,
                    moonraker_url=printer.moonraker_url,
                    api_token=printer.api_token,
                )
                if image is None:
                    await query.answer("Could not fetch snapshot.", show_alert=True)
                    return
                await query.message.reply_photo(
                    photo=image,
                    caption=f"*{name}*",
                    parse_mode="Markdown",
                    reply_markup=_keyboard(),
                )
        except Exception as exc:
            await query.edit_message_text(f"Error: {exc}")
