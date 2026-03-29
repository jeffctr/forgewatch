from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from forgewatch_core.api.deps import SessionDep
from forgewatch_core.domain.printers.schemas import (
    PrinterCreate,
    PrinterResponse,
    PrinterStateResponse,
    PrinterUpdate,
    PrinterWithStateResponse,
)
from forgewatch_core.persistence.repositories.printers import PrinterRepository
from forgewatch_core.shared.errors import PrinterNotFoundError

router = APIRouter(prefix="/printers", tags=["printers"])


def _repo(session: SessionDep) -> PrinterRepository:
    return PrinterRepository(session)


@router.get("", response_model=list[PrinterWithStateResponse])
async def list_printers(
    repo: Annotated[PrinterRepository, Depends(_repo)], request: Request
):
    printers = repo.list_all()
    state_store = request.app.state.printer_state_store
    result = []
    for p in printers:
        state = state_store.get(p.id) if state_store else None
        result.append(
            PrinterWithStateResponse(
                **PrinterResponse.model_validate(p).model_dump(),
                state=PrinterStateResponse.model_validate(state) if state else None,
            )
        )
    return result


@router.post("", response_model=PrinterResponse, status_code=status.HTTP_201_CREATED)
async def create_printer(
    data: PrinterCreate, repo: Annotated[PrinterRepository, Depends(_repo)]
):
    return repo.create(data)


@router.get("/{printer_id}", response_model=PrinterWithStateResponse)
async def get_printer(
    printer_id: str,
    repo: Annotated[PrinterRepository, Depends(_repo)],
    request: Request,
):
    printer = repo.get_by_id(printer_id)
    if not printer:
        raise HTTPException(status_code=404, detail="Printer not found")
    state_store = request.app.state.printer_state_store
    state = state_store.get(printer_id) if state_store else None
    return PrinterWithStateResponse(
        **PrinterResponse.model_validate(printer).model_dump(),
        state=PrinterStateResponse.model_validate(state) if state else None,
    )


@router.patch("/{printer_id}", response_model=PrinterResponse)
async def update_printer(
    printer_id: str,
    data: PrinterUpdate,
    request: Request,
    repo: Annotated[PrinterRepository, Depends(_repo)],
):
    updated = repo.update(printer_id, data)
    if not updated:
        raise HTTPException(status_code=404, detail="Printer not found")

    connector_manager = request.app.state.connector_manager
    state_store = request.app.state.printer_state_store

    # Name-only change: update in-memory state without reconnecting
    if data.name is not None:
        state_store.update_name(printer_id, updated.name)

    # Connectivity-related change: reconnect the Moonraker client
    if any(
        getattr(data, f) is not None for f in ("moonraker_url", "api_token", "enabled")
    ):
        await connector_manager.disconnect_printer(printer_id)
        if updated.enabled:
            await connector_manager.connect_printer(updated)

    return updated


@router.delete("/{printer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_printer(
    printer_id: str, repo: Annotated[PrinterRepository, Depends(_repo)]
):
    if not repo.delete(printer_id):
        raise HTTPException(status_code=404, detail="Printer not found")


@router.get("/{printer_id}/state", response_model=PrinterStateResponse)
async def get_printer_state(printer_id: str, request: Request):
    state_store = request.app.state.printer_state_store
    state = state_store.get(printer_id) if state_store else None
    if not state:
        raise HTTPException(status_code=404, detail="Printer state not found")
    return state
