"""
PrinterConnectorManager — owns all Moonraker websocket and command clients.
Supports dynamically adding/removing printers at runtime so the REST config
endpoint can connect a newly registered printer without restarting the service.
"""

from typing import Optional

import structlog

from forgewatch_core.api.ws.events import WSEventType
from forgewatch_core.api.ws.manager import ConnectionManager
from forgewatch_core.domain.printers.models import Printer
from forgewatch_core.domain.printers.service import PrinterStateStore
from forgewatch_core.engine.event_bus import EventBus
from forgewatch_core.engine.rule_runner import RuleRunner
from forgewatch_core.integrations.moonraker.client import MoonrakerClient
from forgewatch_core.integrations.moonraker.commands import MoonrakerCommandClient
from forgewatch_core.integrations.moonraker.parser import PrinterStateUpdate
from forgewatch_core.shared.enums import ConnectionState

log = structlog.get_logger(__name__)


class PrinterConnectorManager:
    def __init__(
        self,
        state_store: PrinterStateStore,
        rule_runner: RuleRunner,
        event_bus: EventBus,
        ws_broadcast: ConnectionManager,
    ) -> None:
        self._state_store = state_store
        self._rule_runner = rule_runner
        self._event_bus = event_bus
        self._ws = ws_broadcast
        self._ws_clients: dict[str, MoonrakerClient] = {}
        self._cmd_clients: dict[str, MoonrakerCommandClient] = {}

    # ── Callbacks passed into MoonrakerClient ────────────────────────────

    async def _on_state_update(self, update: PrinterStateUpdate) -> None:
        state = self._state_store.apply_update(update)
        await self._rule_runner.evaluate(state)
        await self._ws.broadcast(
            WSEventType.PRINTER_STATE_UPDATED,
            {
                "printer_id": state.printer_id,
                "print_state": state.print_state,
                "progress": state.progress,
                "extruder_temp": state.extruder_temp,
                "bed_temp": state.bed_temp,
                "connection_state": state.connection_state,
            },
        )

    async def _on_connection_change(
        self, printer_id: str, conn_state: ConnectionState
    ) -> None:
        state = self._state_store.set_connection(printer_id, conn_state)
        log.info("Connection state changed", printer_id=printer_id, state=conn_state)
        # Run rules on every connection change — catches disconnect/reconnect alerts
        await self._rule_runner.evaluate(state)
        await self._ws.broadcast(
            WSEventType.PRINTER_STATE_UPDATED,
            {
                "printer_id": printer_id,
                "connection_state": conn_state,
            },
        )

    # ── Public API ────────────────────────────────────────────────────────

    async def connect_printer(self, printer: Printer) -> None:
        """Register state slot and start websocket + command clients for a printer."""
        if printer.id in self._ws_clients:
            log.warning("Printer already connected", printer_id=printer.id)
            return

        self._state_store.register(printer.id, printer.name)

        ws_client = MoonrakerClient(
            printer_id=printer.id,
            moonraker_url=printer.moonraker_url,
            on_state_update=self._on_state_update,
            on_connection_change=self._on_connection_change,
            api_token=printer.api_token,
        )
        cmd_client = MoonrakerCommandClient(
            moonraker_url=printer.moonraker_url,
            api_token=printer.api_token,
        )
        self._ws_clients[printer.id] = ws_client
        self._cmd_clients[printer.id] = cmd_client

        await ws_client.start()
        log.info("Printer connector started", printer_id=printer.id, name=printer.name)

    async def disconnect_printer(self, printer_id: str) -> None:
        """Stop and remove connectors for a printer."""
        ws_client = self._ws_clients.pop(printer_id, None)
        self._cmd_clients.pop(printer_id, None)
        self._state_store.unregister(printer_id)
        if ws_client:
            await ws_client.stop()
            log.info("Printer connector stopped", printer_id=printer_id)

    def get_cmd_client(self, printer_id: str) -> Optional[MoonrakerCommandClient]:
        return self._cmd_clients.get(printer_id)

    async def stop_all(self) -> None:
        for client in list(self._ws_clients.values()):
            await client.stop()
        self._ws_clients.clear()
        self._cmd_clients.clear()
