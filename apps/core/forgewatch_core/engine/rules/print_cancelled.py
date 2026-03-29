from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, PrintState


class PrintCancelledRule(Rule):
    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        if state.print_state == PrintState.CANCELLED:
            name = state.printer_name or state.printer_id
            return RuleResult(
                alert_type=AlertType.PRINT_CANCELLED,
                severity=AlertSeverity.WARNING,
                title="Print cancelled",
                message=f"Print cancelled on *{name}*: {state.current_file or 'unknown file'}.",
                fingerprint=f"{state.printer_id}:{AlertType.PRINT_CANCELLED}",
                payload={"file": state.current_file},
            )
        return None
