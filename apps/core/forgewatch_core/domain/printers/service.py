"""
In-memory PrinterStateStore.
Holds the latest known state per printer and applies incremental updates.
"""

from copy import deepcopy
from datetime import datetime
from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.integrations.moonraker.parser import PrinterStateUpdate
from forgewatch_core.shared.enums import ConnectionState, KlippyState, PrintState
from forgewatch_core.shared.time import utc_now


class PrinterStateStore:
    def __init__(self) -> None:
        self._states: dict[str, PrinterState] = {}

    def register(self, printer_id: str, printer_name: str = "") -> None:
        if printer_id not in self._states:
            self._states[printer_id] = PrinterState(
                printer_id=printer_id, printer_name=printer_name
            )

    def apply_update(self, update: PrinterStateUpdate) -> PrinterState:
        state = self._states.setdefault(
            update.printer_id, PrinterState(printer_id=update.printer_id)
        )

        if update.klippy_state is not None:
            state.klippy_state = update.klippy_state

        if update.print_state is not None:
            state.print_state = update.print_state

        if update.current_file is not None:
            state.current_file = update.current_file

        if update.progress is not None:
            state.progress = update.progress

        if update.extruder_temp is not None:
            state.extruder_temp = update.extruder_temp

        if update.extruder_target is not None:
            state.extruder_target = update.extruder_target

        if update.bed_temp is not None:
            state.bed_temp = update.bed_temp

        if update.bed_target is not None:
            state.bed_target = update.bed_target

        state.last_update_at = utc_now()
        return deepcopy(state)

    def set_connection(
        self, printer_id: str, connection_state: ConnectionState
    ) -> PrinterState:
        state = self._states.setdefault(printer_id, PrinterState(printer_id=printer_id))
        state.connection_state = connection_state
        state.last_update_at = utc_now()
        return deepcopy(state)

    def get(self, printer_id: str) -> Optional[PrinterState]:
        return deepcopy(self._states.get(printer_id))

    def resolve(self, identifier: str) -> Optional[PrinterState]:
        """Look up by printer_id first, then by name (case-insensitive)."""
        if identifier in self._states:
            return deepcopy(self._states[identifier])
        identifier_lower = identifier.lower()
        for state in self._states.values():
            if state.printer_name.lower() == identifier_lower:
                return deepcopy(state)
        return None

    def get_all(self) -> dict[str, PrinterState]:
        return {pid: deepcopy(s) for pid, s in self._states.items()}

    def update_name(self, printer_id: str, printer_name: str) -> None:
        if printer_id in self._states:
            self._states[printer_id].printer_name = printer_name

    def unregister(self, printer_id: str) -> None:
        self._states.pop(printer_id, None)
