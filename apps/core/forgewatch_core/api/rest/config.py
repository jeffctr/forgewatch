"""Printer configuration endpoints — add/list/delete printers at runtime."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from forgewatch_core.api.deps import SessionDep
from forgewatch_core.domain.printers.schemas import PrinterCreate, PrinterResponse
from forgewatch_core.persistence.repositories.printers import PrinterRepository
from forgewatch_core.shared.ids import slug_from_name

router = APIRouter(prefix="/config", tags=["config"])


def _repo(session: SessionDep) -> PrinterRepository:
    return PrinterRepository(session)


@router.get("/printers", response_model=list[PrinterResponse])
async def list_configured_printers(repo: Annotated[PrinterRepository, Depends(_repo)]):
    return repo.list_all()


@router.post(
    "/printers", response_model=PrinterResponse, status_code=status.HTTP_201_CREATED
)
async def add_printer(
    data: PrinterCreate,
    request: Request,
    repo: Annotated[PrinterRepository, Depends(_repo)],
):
    slug = slug_from_name(data.name)
    if repo.get_by_slug(slug):
        raise HTTPException(
            status_code=409, detail="A printer with this name already exists."
        )

    printer = repo.create(data)

    # Dynamically start the Moonraker connector without restarting the service
    connector_manager = request.app.state.connector_manager
    await connector_manager.connect_printer(printer)

    return printer


@router.delete("/printers/{printer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_printer(
    printer_id: str,
    request: Request,
    repo: Annotated[PrinterRepository, Depends(_repo)],
):
    if not repo.get_by_id(printer_id):
        raise HTTPException(status_code=404, detail="Printer not found.")

    connector_manager = request.app.state.connector_manager
    await connector_manager.disconnect_printer(printer_id)
    repo.delete(printer_id)
