from datetime import datetime
from typing import Any, Optional

from sqlmodel import Field, SQLModel

from forgewatch_core.shared.enums import AlertSeverity, AlertStatus, AlertType
from forgewatch_core.shared.ids import new_id
from forgewatch_core.shared.time import utc_now


class Alert(SQLModel, table=True):
    __tablename__ = "alerts"

    id: str = Field(default_factory=new_id, primary_key=True)
    printer_id: str = Field(foreign_key="printers.id", index=True)
    type: str  # AlertType value
    severity: str  # AlertSeverity value
    title: str
    message: str
    # Fingerprint deduplicates recurring alerts (e.g. "{printer_id}:{type}")
    fingerprint: str = Field(index=True)
    status: str = Field(default=AlertStatus.ACTIVE)
    first_seen_at: datetime = Field(default_factory=utc_now)
    last_seen_at: datetime = Field(default_factory=utc_now)
    acknowledged_at: Optional[datetime] = Field(default=None)
    acknowledged_by: Optional[str] = Field(default=None)
    # JSON blob for extra context (temperatures, file names, etc.)
    payload: Optional[str] = Field(default=None)
