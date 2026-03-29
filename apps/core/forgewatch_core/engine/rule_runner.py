"""
Runs all registered rules against a printer state snapshot
and publishes resulting alerts via the event bus.
"""

import json
from typing import Optional

import structlog

from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.event_bus import EventBus, Topics
from forgewatch_core.engine.notifications.dedupe import AlertDeduplicator
from forgewatch_core.engine.rules.base import Rule, RuleResult
from forgewatch_core.engine.rules.connection_lost import ConnectionLostRule
from forgewatch_core.engine.rules.connection_restored import ConnectionRestoredRule
from forgewatch_core.shared.enums import AlertType
from forgewatch_core.engine.rules.klippy_error import KlippyErrorRule
from forgewatch_core.engine.rules.print_cancelled import PrintCancelledRule
from forgewatch_core.engine.rules.print_paused import PrintPausedRule
from forgewatch_core.engine.rules.print_started import PrintStartedRule
from forgewatch_core.engine.rules.stalled_progress import StalledProgressRule
from forgewatch_core.engine.rules.temp_drift import TempDriftRule
from forgewatch_core.shared.ids import new_id
from forgewatch_core.shared.time import utc_now

log = structlog.get_logger(__name__)


def build_default_rules(
    stalled_minutes: int = 10,
    temp_threshold: float = 5.0,
    temp_duration: int = 120,
) -> list[Rule]:
    return [
        ConnectionLostRule(),
        ConnectionRestoredRule(),
        KlippyErrorRule(),
        PrintStartedRule(),
        PrintPausedRule(),
        PrintCancelledRule(),
        StalledProgressRule(threshold_minutes=stalled_minutes),
        TempDriftRule(threshold_celsius=temp_threshold, duration_seconds=temp_duration),
    ]


class RuleRunner:
    def __init__(
        self,
        rules: list[Rule],
        deduplicator: "AlertDeduplicator",
        event_bus: EventBus,
    ) -> None:
        self._rules = rules
        self._dedup = deduplicator
        self._bus = event_bus

    async def evaluate(self, state: PrinterState) -> None:
        for rule in self._rules:
            try:
                result = await rule.evaluate(state)
            except Exception as exc:
                log.error(
                    "Rule evaluation error", rule=type(rule).__name__, error=str(exc)
                )
                continue

            if result is None:
                continue

            alert = self._dedup.resolve(result)
            if alert is None:
                continue

            # When a reconnect fires, clear the disconnect fingerprint so the
            # next disconnect will alert immediately (not wait for cooldown to expire)
            if result.alert_type == AlertType.PRINTER_RECONNECTED:
                self._dedup.clear(
                    f"{state.printer_id}:{AlertType.PRINTER_DISCONNECTED}"
                )

            log.info(
                "Alert fired",
                type=result.alert_type,
                severity=result.severity,
                printer_id=state.printer_id,
            )
            await self._bus.publish(Topics.ALERT_CREATED, alert=alert)
