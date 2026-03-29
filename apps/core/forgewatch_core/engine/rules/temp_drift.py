"""
Fire an alert when actual temperature falls below target by more than
`threshold_celsius` for longer than `duration_seconds` while printing.
"""

from datetime import UTC, datetime, timedelta
from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, PrintState


class TempDriftRule(Rule):
    def __init__(
        self,
        threshold_celsius: float = 5.0,
        duration_seconds: int = 120,
    ) -> None:
        self._threshold = threshold_celsius
        self._duration = timedelta(seconds=duration_seconds)
        # per-printer: { printer_id: {"extruder": datetime | None, "bed": datetime | None} }
        self._drift_since: dict[str, dict[str, Optional[datetime]]] = {}

    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        if state.print_state != PrintState.PRINTING:
            self._drift_since.pop(state.printer_id, None)
            return None

        now = datetime.now(UTC)
        name = state.printer_name or state.printer_id
        tracker = self._drift_since.setdefault(
            state.printer_id, {"extruder": None, "bed": None}
        )

        # Check extruder
        result = self._check(
            tracker,
            "extruder",
            state.extruder_temp,
            state.extruder_target,
            state.printer_id,
            name,
            AlertType.TEMP_DRIFT_EXTRUDER,
            "Extruder",
            now,
        )
        if result:
            return result

        # Check bed
        return self._check(
            tracker,
            "bed",
            state.bed_temp,
            state.bed_target,
            state.printer_id,
            name,
            AlertType.TEMP_DRIFT_BED,
            "Bed",
            now,
        )

    def _check(
        self,
        tracker: dict,
        key: str,
        actual: float,
        target: float,
        printer_id: str,
        printer_name: str,
        alert_type: AlertType,
        label: str,
        now: datetime,
    ) -> Optional[RuleResult]:
        if target > 0 and (target - actual) >= self._threshold:
            if tracker[key] is None:
                tracker[key] = now
            elif now - tracker[key] >= self._duration:
                return RuleResult(
                    alert_type=alert_type,
                    severity=AlertSeverity.WARNING,
                    title=f"{label} temperature drift",
                    message=(
                        f"{label} temp on *{printer_name}* is {actual:.1f}°C "
                        f"(target {target:.1f}°C) — {target - actual:.1f}°C below target."
                    ),
                    fingerprint=f"{printer_id}:{alert_type}",
                    payload={"actual": actual, "target": target},
                )
        else:
            tracker[key] = None
        return None
