from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, KlippyState


class KlippyErrorRule(Rule):
    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        if state.klippy_state in (KlippyState.SHUTDOWN, KlippyState.ERROR):
            name = state.printer_name or state.printer_id
            alert_type = (
                AlertType.KLIPPY_SHUTDOWN
                if state.klippy_state == KlippyState.SHUTDOWN
                else AlertType.KLIPPY_ERROR
            )
            return RuleResult(
                alert_type=alert_type,
                severity=AlertSeverity.CRITICAL,
                title="Klippy shutdown / error",
                message=f"Klippy is in state '{state.klippy_state}' on *{name}*.",
                fingerprint=f"{state.printer_id}:{alert_type}",
                payload={"klippy_state": state.klippy_state},
            )
        return None
