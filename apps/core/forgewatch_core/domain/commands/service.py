"""
Control Command Service.
Validates, executes, and logs printer control commands.
Creates a DB session per operation — safe for both SQLite and Postgres.
"""

from typing import TYPE_CHECKING, Optional

import structlog
from sqlalchemy import Engine

from forgewatch_core.domain.commands.models import CommandLog
from forgewatch_core.domain.printers.service import PrinterStateStore
from forgewatch_core.engine.event_bus import EventBus, Topics
from forgewatch_core.integrations.moonraker.commands import MoonrakerCommandClient
from forgewatch_core.persistence.repositories.commands import CommandRepository
from forgewatch_core.shared.enums import CommandSource, CommandStatus, PrintState
from forgewatch_core.shared.errors import (
    CommandError,
    CommandNotAllowedError,
    PrinterNotFoundError,
)
from forgewatch_core.shared.ids import new_id

if TYPE_CHECKING:
    from forgewatch_core.integrations.moonraker.connector_manager import (
        PrinterConnectorManager,
    )

log = structlog.get_logger(__name__)

_ALLOWED_COMMANDS = {"pause", "resume", "cancel"}


class CommandService:
    def __init__(
        self,
        connector_manager: "PrinterConnectorManager",
        state_store: PrinterStateStore,
        db_engine: Engine,
        event_bus: EventBus,
    ) -> None:
        self._connectors = connector_manager
        self._state_store = state_store
        self._engine = db_engine
        self._bus = event_bus

    async def pause(
        self,
        printer_id: str,
        source: CommandSource = CommandSource.API,
        requested_by: Optional[str] = None,
    ) -> CommandLog:
        return await self._execute("pause", printer_id, source, requested_by)

    async def resume(
        self,
        printer_id: str,
        source: CommandSource = CommandSource.API,
        requested_by: Optional[str] = None,
    ) -> CommandLog:
        return await self._execute("resume", printer_id, source, requested_by)

    async def cancel(
        self,
        printer_id: str,
        source: CommandSource = CommandSource.API,
        requested_by: Optional[str] = None,
    ) -> CommandLog:
        return await self._execute("cancel", printer_id, source, requested_by)

    async def _execute(
        self,
        command: str,
        printer_id: str,
        source: CommandSource,
        requested_by: Optional[str],
    ) -> CommandLog:
        if command not in _ALLOWED_COMMANDS:
            raise CommandNotAllowedError(f"Command '{command}' is not allowed.")

        client = self._connectors.get_cmd_client(printer_id)
        if client is None:
            raise PrinterNotFoundError(printer_id)
        self._validate_command_state(command, printer_id)

        from sqlmodel import Session

        with Session(self._engine) as session:
            repo = CommandRepository(session)
            log_entry = repo.create(
                CommandLog(
                    id=new_id(),
                    printer_id=printer_id,
                    source=source,
                    command=command,
                    requested_by=requested_by,
                    status=CommandStatus.PENDING,
                )
            )

            try:
                if command == "pause":
                    await client.pause()
                elif command == "resume":
                    await client.resume()
                elif command == "cancel":
                    await client.cancel()

                repo.mark_result(log_entry.id, CommandStatus.CONFIRMED, "OK")
                log_entry.status = CommandStatus.CONFIRMED
                log_entry.result_message = "OK"
                log.info("Command executed", command=command, printer_id=printer_id)
            except Exception as exc:
                repo.mark_result(log_entry.id, CommandStatus.FAILED, str(exc))
                log_entry.status = CommandStatus.FAILED
                log_entry.result_message = str(exc)
                log.error(
                    "Command failed",
                    command=command,
                    printer_id=printer_id,
                    error=str(exc),
                )
                raise

        await self._bus.publish(
            Topics.COMMAND_RESULT,
            printer_id=printer_id,
            command=command,
            status=log_entry.status,
        )
        return log_entry

    def _validate_command_state(self, command: str, printer_id: str) -> None:
        state = self._state_store.get(printer_id)
        if state is None:
            raise PrinterNotFoundError(printer_id)

        if command == "pause" and state.print_state != PrintState.PRINTING:
            raise CommandError(
                f"Cannot pause printer '{state.printer_name or printer_id}': no active print is running.",
                printer_id=printer_id,
            )

        if command == "resume" and state.print_state != PrintState.PAUSED:
            raise CommandError(
                f"Cannot resume printer '{state.printer_name or printer_id}': printer is not paused.",
                printer_id=printer_id,
            )
