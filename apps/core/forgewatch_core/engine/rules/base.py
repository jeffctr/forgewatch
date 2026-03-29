"""Base class for all alert rules."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.shared.enums import AlertSeverity, AlertType


@dataclass
class RuleResult:
    """Returned by a rule when it fires."""

    alert_type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    fingerprint: str  # dedup key, usually f"{printer_id}:{alert_type}"
    payload: Optional[dict] = None


class Rule(ABC):
    """Evaluate a printer state snapshot and optionally produce an alert."""

    @abstractmethod
    async def evaluate(self, state: PrinterState) -> Optional[RuleResult]:
        """Return a RuleResult if the rule fires, else None."""
