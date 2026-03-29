from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, ConnectionState


class ConnectionRestoredRule(Rule):
    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        if state.connection_state == ConnectionState.CONNECTED:
            name = state.printer_name or state.printer_id
            return RuleResult(
                alert_type=AlertType.PRINTER_RECONNECTED,
                severity=AlertSeverity.INFO,
                title="Printer reconnected",
                message=f"*{name}* is back online.",
                fingerprint=f"{state.printer_id}:{AlertType.PRINTER_RECONNECTED}",
            )
        return None
