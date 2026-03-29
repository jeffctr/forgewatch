from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, PrintState


class PrintStartedRule(Rule):
    def __init__(self) -> None:
        self._was_printing: dict[str, bool] = {}

    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        is_printing = state.print_state == PrintState.PRINTING
        was_printing = self._was_printing.get(state.printer_id, False)
        self._was_printing[state.printer_id] = is_printing

        if not is_printing or was_printing:
            return None

        name = state.printer_name or state.printer_id
        return RuleResult(
            alert_type=AlertType.PRINT_STARTED,
            severity=AlertSeverity.INFO,
            title="Print started",
            message=f"Print started on {name}: {state.current_file or 'unknown file'}.",
            fingerprint=f"{state.printer_id}:{AlertType.PRINT_STARTED}",
            payload={"file": state.current_file},
        )
