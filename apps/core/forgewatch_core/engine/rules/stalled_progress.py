from datetime import UTC, datetime, timedelta
from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.shared.enums import AlertSeverity, AlertType, PrintState


class StalledProgressRule(Rule):
    def __init__(self, threshold_minutes: int = 10) -> None:
        self._threshold = timedelta(minutes=threshold_minutes)
        # Track per-printer: (last_seen_progress, timestamp_at_that_progress)
        self._progress_snapshots: dict[str, tuple[float, datetime]] = {}

    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        if state.print_state != PrintState.PRINTING:
            self._progress_snapshots.pop(state.printer_id, None)
            return None

        now = datetime.now(UTC)
        current_progress = state.progress

        if state.printer_id not in self._progress_snapshots:
            self._progress_snapshots[state.printer_id] = (current_progress, now)
            return None

        last_progress, last_seen_at = self._progress_snapshots[state.printer_id]

        if current_progress > last_progress:
            # Progress advanced — reset
            self._progress_snapshots[state.printer_id] = (current_progress, now)
            return None

        if now - last_seen_at >= self._threshold:
            name = state.printer_name or state.printer_id
            return RuleResult(
                alert_type=AlertType.STALLED_PROGRESS,
                severity=AlertSeverity.ERROR,
                title="Print progress stalled",
                message=(
                    f"No progress for {int((now - last_seen_at).total_seconds() // 60)} minutes "
                    f"on *{name}* (progress: {current_progress:.1%})."
                ),
                fingerprint=f"{state.printer_id}:{AlertType.STALLED_PROGRESS}",
                payload={"progress": current_progress, "file": state.current_file},
            )
        return None
