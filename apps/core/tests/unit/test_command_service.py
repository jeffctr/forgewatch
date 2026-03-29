from types import SimpleNamespace

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from forgewatch_core.domain.commands.models import CommandLog
from forgewatch_core.domain.commands.service import CommandService
from forgewatch_core.domain.printers.models import Printer
from forgewatch_core.domain.printers.service import PrinterStateStore
from forgewatch_core.engine.event_bus import EventBus
from forgewatch_core.shared.enums import CommandSource, CommandStatus, PrintState
from forgewatch_core.shared.errors import CommandError


class FakeMoonrakerCommandClient:
    def __init__(self) -> None:
        self.pause_calls = 0
        self.resume_calls = 0
        self.cancel_calls = 0

    async def pause(self) -> dict[str, str]:
        self.pause_calls += 1
        return {"result": "ok"}

    async def resume(self) -> dict[str, str]:
        self.resume_calls += 1
        return {"result": "ok"}

    async def cancel(self) -> dict[str, str]:
        self.cancel_calls += 1
        return {"result": "ok"}


def _make_service(print_state: PrintState):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    printer_id = "printer-1"
    printer_name = "voron24"
    printer = Printer(
        id=printer_id,
        name=printer_name,
        slug="voron24",
        moonraker_url="ws://printer.local/websocket",
    )
    with Session(engine) as session:
        session.add(printer)
        session.commit()

    state_store = PrinterStateStore()
    state_store.register(printer_id, printer_name)
    state = state_store.get(printer_id)
    assert state is not None
    state.print_state = print_state
    state_store._states[printer_id] = state

    client = FakeMoonrakerCommandClient()
    connector_manager = SimpleNamespace(get_cmd_client=lambda current_printer_id: client if current_printer_id == printer_id else None)
    service = CommandService(
        connector_manager=connector_manager,
        state_store=state_store,
        db_engine=engine,
        event_bus=EventBus(),
    )
    return service, engine, client, printer_id


def _list_command_logs(engine) -> list[CommandLog]:
    with Session(engine) as session:
        return list(session.exec(select(CommandLog)).all())


@pytest.mark.asyncio
async def test_pause_rejects_when_no_active_print() -> None:
    service, engine, client, printer_id = _make_service(PrintState.STANDBY)

    with pytest.raises(CommandError, match="no active print is running"):
        await service.pause(printer_id, source=CommandSource.API, requested_by="tester")

    assert client.pause_calls == 0
    assert _list_command_logs(engine) == []


@pytest.mark.asyncio
async def test_resume_rejects_when_printer_is_not_paused() -> None:
    service, engine, client, printer_id = _make_service(PrintState.PRINTING)

    with pytest.raises(CommandError, match="printer is not paused"):
        await service.resume(printer_id, source=CommandSource.API, requested_by="tester")

    assert client.resume_calls == 0
    assert _list_command_logs(engine) == []


@pytest.mark.asyncio
async def test_pause_succeeds_when_print_is_active() -> None:
    service, engine, client, printer_id = _make_service(PrintState.PRINTING)

    await service.pause(printer_id, source=CommandSource.API, requested_by="tester")

    assert client.pause_calls == 1

    persisted_logs = _list_command_logs(engine)
    assert len(persisted_logs) == 1
    assert persisted_logs[0].command == "pause"
    assert persisted_logs[0].status == CommandStatus.CONFIRMED
    assert persisted_logs[0].result_message == "OK"
