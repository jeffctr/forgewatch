import json
from typing import Optional

from sqlmodel import Session, select

from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.shared.enums import AlertStatus
from forgewatch_core.shared.ids import new_id
from forgewatch_core.shared.time import utc_now


class AlertRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, alert: Alert) -> Alert:
        self._session.add(alert)
        self._session.commit()
        self._session.refresh(alert)
        return alert

    def get_by_id(self, alert_id: str) -> Optional[Alert]:
        return self._session.get(Alert, alert_id)

    def get_active_by_fingerprint(self, fingerprint: str) -> Optional[Alert]:
        return self._session.exec(
            select(Alert)
            .where(Alert.fingerprint == fingerprint)
            .where(Alert.status == AlertStatus.ACTIVE)
        ).first()

    def list_active(self, printer_id: Optional[str] = None) -> list[Alert]:
        stmt = select(Alert).where(Alert.status == AlertStatus.ACTIVE)
        if printer_id:
            stmt = stmt.where(Alert.printer_id == printer_id)
        stmt = stmt.order_by(Alert.last_seen_at.desc())  # type: ignore[arg-type]
        return list(self._session.exec(stmt).all())

    def acknowledge(self, alert_id: str, acknowledged_by: str) -> Optional[Alert]:
        alert = self.get_by_id(alert_id)
        if not alert:
            return None
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_at = utc_now()
        alert.acknowledged_by = acknowledged_by
        self._session.add(alert)
        self._session.commit()
        self._session.refresh(alert)
        return alert

    def bump_last_seen(self, alert_id: str) -> None:
        alert = self.get_by_id(alert_id)
        if alert:
            alert.last_seen_at = utc_now()
            self._session.add(alert)
            self._session.commit()

    def resolve_all_for_printer(self, printer_id: str, alert_type: str) -> None:
        alerts = self._session.exec(
            select(Alert)
            .where(Alert.printer_id == printer_id)
            .where(Alert.type == alert_type)
            .where(Alert.status == AlertStatus.ACTIVE)
        ).all()
        for alert in alerts:
            alert.status = AlertStatus.RESOLVED
            self._session.add(alert)
        self._session.commit()
