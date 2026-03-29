"""Periodic housekeeping — resolve stale alerts, clean up old records."""

import structlog
from sqlmodel import Session, select

from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.shared.enums import AlertStatus
from forgewatch_core.shared.time import utc_now

log = structlog.get_logger(__name__)


async def resolve_stale_alerts(session: Session, max_age_hours: int = 24) -> int:
    """
    Mark ACTIVE alerts as RESOLVED if they haven't been updated in `max_age_hours`.
    Returns the number of alerts resolved.
    """
    from datetime import timedelta

    cutoff = utc_now() - timedelta(hours=max_age_hours)
    alerts = session.exec(
        select(Alert)
        .where(Alert.status == AlertStatus.ACTIVE)
        .where(Alert.last_seen_at < cutoff)
    ).all()

    for alert in alerts:
        alert.status = AlertStatus.RESOLVED
        session.add(alert)

    session.commit()
    if alerts:
        log.info("Resolved stale alerts", count=len(alerts))
    return len(alerts)
