from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, PrintState


class PrintCompletedRule(Rule):
    def __init__(self) -> None:
        self._last_print_state: dict[str, str] = {}

    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        previous_state = self._last_print_state.get(state.printer_id)
        self._last_print_state[state.printer_id] = state.print_state

        if state.print_state != PrintState.COMPLETE:
            return None

        if previous_state != PrintState.PRINTING:
            return None

        name = state.printer_name or state.printer_id
        return RuleResult(
            alert_type=AlertType.PRINT_COMPLETED,
            severity=AlertSeverity.INFO,
            title="Print completed",
            message=f"Print completed on *{name}*: {state.current_file or 'unknown file'}.",
            fingerprint=f"{state.printer_id}:{AlertType.PRINT_COMPLETED}",
            payload={"file": state.current_file},
        )
