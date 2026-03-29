from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel

from forgewatch_core.shared.enums import AlertSeverity, AlertStatus, AlertType


class AlertResponse(BaseModel):
    id: str
    printer_id: str
    type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    fingerprint: str
    status: AlertStatus
    first_seen_at: datetime
    last_seen_at: datetime
    acknowledged_at: Optional[datetime]
    acknowledged_by: Optional[str]
    payload: Optional[str]

    model_config = {"from_attributes": True}


class AlertAckRequest(BaseModel):
    acknowledged_by: str = "api"
