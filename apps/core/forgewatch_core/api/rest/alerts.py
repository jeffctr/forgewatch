from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from typing import Annotated

from forgewatch_core.api.deps import SessionDep
from forgewatch_core.domain.alerts.schemas import AlertAckRequest, AlertResponse
from forgewatch_core.persistence.repositories.alerts import AlertRepository

router = APIRouter(prefix="/alerts", tags=["alerts"])


def _repo(session: SessionDep) -> AlertRepository:
    return AlertRepository(session)


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    repo: Annotated[AlertRepository, Depends(_repo)],
    printer_id: Optional[str] = None,
):
    return repo.list_active(printer_id=printer_id)


@router.post("/{alert_id}/ack", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: str,
    body: AlertAckRequest,
    repo: Annotated[AlertRepository, Depends(_repo)],
):
    alert = repo.acknowledge(alert_id, body.acknowledged_by)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
