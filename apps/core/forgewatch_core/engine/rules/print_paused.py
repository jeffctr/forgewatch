from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, PrintState


class PrintPausedRule(Rule):
    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        # Only alert if paused by the system (not user-initiated)
        if state.print_state == PrintState.PAUSED and not state.paused_by_system:
            name = state.printer_name or state.printer_id
            return RuleResult(
                alert_type=AlertType.PRINT_PAUSED,
                severity=AlertSeverity.WARNING,
                title="Print paused",
                message=f"Print paused on *{name}*: {state.current_file or 'unknown file'}.",
                fingerprint=f"{state.printer_id}:{AlertType.PRINT_PAUSED}",
                payload={"file": state.current_file},
            )
        return None
