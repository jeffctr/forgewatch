from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, ConnectionState


_DISCONNECTED_STATES = {ConnectionState.DISCONNECTED, ConnectionState.RECONNECTING}


class ConnectionLostRule(Rule):
    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        if state.connection_state in _DISCONNECTED_STATES:
            name = state.printer_name or state.printer_id
            return RuleResult(
                alert_type=AlertType.PRINTER_DISCONNECTED,
                severity=AlertSeverity.ERROR,
                title="Printer disconnected",
                message=f"Lost connection to *{name}*.",
                fingerprint=f"{state.printer_id}:{AlertType.PRINTER_DISCONNECTED}",
            )
        return None
