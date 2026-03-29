"""
In-memory alert deduplication by fingerprint.
Returns None if the alert was seen recently (within cooldown).
Returns an Alert object if it's new or the cooldown has expired.
"""

from datetime import UTC, datetime, timedelta
from typing import Optional

from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.engine.rules.base import RuleResult
from forgewatch_core.shared.ids import new_id
from forgewatch_core.shared.time import utc_now


class AlertDeduplicator:
    def __init__(self, cooldown_seconds: int = 300) -> None:
        self._cooldown = timedelta(seconds=cooldown_seconds)
        # fingerprint -> last_fired_at
        self._seen: dict[str, datetime] = {}

    def resolve(self, result: RuleResult) -> Optional[Alert]:
        """
        Return an Alert if this result should be sent (new or cooled down),
        or None if it's a duplicate within the cooldown window.
        """
        now = datetime.now(UTC)
        last = self._seen.get(result.fingerprint)

        if last is not None and now - last < self._cooldown:
            return None

        self._seen[result.fingerprint] = now

        import json

        return Alert(
            id=new_id(),
            printer_id=result.fingerprint.split(":")[0],
            type=result.alert_type,
            severity=result.severity,
            title=result.title,
            message=result.message,
            fingerprint=result.fingerprint,
            payload=json.dumps(result.payload) if result.payload else None,
        )

    def clear(self, fingerprint: str) -> None:
        self._seen.pop(fingerprint, None)
