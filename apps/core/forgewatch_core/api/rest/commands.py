from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from forgewatch_core.domain.commands.schemas import CommandLogResponse, CommandRequest
from forgewatch_core.shared.errors import CommandError, PrinterNotFoundError

router = APIRouter(tags=["commands"])


@router.post("/printers/{printer_id}/pause", response_model=CommandLogResponse)
async def pause_printer(printer_id: str, body: CommandRequest, request: Request):
    return await _run_command("pause", printer_id, body, request)


@router.post("/printers/{printer_id}/resume", response_model=CommandLogResponse)
async def resume_printer(printer_id: str, body: CommandRequest, request: Request):
    return await _run_command("resume", printer_id, body, request)


@router.post("/printers/{printer_id}/cancel", response_model=CommandLogResponse)
async def cancel_printer(printer_id: str, body: CommandRequest, request: Request):
    return await _run_command("cancel", printer_id, body, request)


async def _run_command(
    command: str, printer_id: str, body: CommandRequest, request: Request
):
    cmd_service = request.app.state.command_service
    if not cmd_service:
        raise HTTPException(status_code=503, detail="Command service unavailable")
    try:
        if command == "pause":
            return await cmd_service.pause(printer_id, body.source, body.requested_by)
        elif command == "resume":
            return await cmd_service.resume(printer_id, body.source, body.requested_by)
        elif command == "cancel":
            return await cmd_service.cancel(printer_id, body.source, body.requested_by)
    except PrinterNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except CommandError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
