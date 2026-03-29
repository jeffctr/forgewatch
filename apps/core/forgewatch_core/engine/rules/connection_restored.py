from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, ConnectionState


class ConnectionRestoredRule(Rule):
    def __init__(self) -> None:
        self._last_connection_state: dict[str, str] = {}

    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        previous_state = self._last_connection_state.get(state.printer_id)
        self._last_connection_state[state.printer_id] = state.connection_state

        if state.connection_state != ConnectionState.CONNECTED:
            return None

        if previous_state not in {
            ConnectionState.DISCONNECTED,
            ConnectionState.RECONNECTING,
        }:
            return None

        name = state.printer_name or state.printer_id
        return RuleResult(
            alert_type=AlertType.PRINTER_RECONNECTED,
            severity=AlertSeverity.INFO,
            title="Printer reconnected",
            message=f"*{name}* is back online.",
            fingerprint=f"{state.printer_id}:{AlertType.PRINTER_RECONNECTED}",
        )
