from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from forgewatch_core.api.rest import commands
from forgewatch_core.shared.enums import CommandSource, CommandStatus
from forgewatch_core.shared.errors import CommandError


class FakeCommandService:
    async def pause(self, printer_id: str, source: CommandSource, requested_by: str | None):
        raise CommandError(
            "Cannot pause printer 'voron24': no active print is running.",
            printer_id=printer_id,
        )

    async def resume(self, printer_id: str, source: CommandSource, requested_by: str | None):
        raise CommandError(
            "Cannot resume printer 'voron24': printer is not paused.",
            printer_id=printer_id,
        )

    async def cancel(self, printer_id: str, source: CommandSource, requested_by: str | None):
        return {
            "id": "cmd-1",
            "printer_id": printer_id,
            "source": source,
            "command": "cancel",
            "requested_by": requested_by,
            "status": CommandStatus.CONFIRMED,
            "result_message": "OK",
            "created_at": datetime.now(timezone.utc),
        }


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(commands.router, prefix="/api/v1")
    app.state.command_service = FakeCommandService()
    return TestClient(app)


def test_pause_endpoint_returns_clear_400_when_no_active_print() -> None:
    client = _make_client()

    response = client.post(
        "/api/v1/printers/printer-1/pause",
        json={"source": "api", "requested_by": "tester"},
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Cannot pause printer 'voron24': no active print is running.",
    }


def test_resume_endpoint_returns_clear_400_when_printer_is_not_paused() -> None:
    client = _make_client()

    response = client.post(
        "/api/v1/printers/printer-1/resume",
        json={"source": "api", "requested_by": "tester"},
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Cannot resume printer 'voron24': printer is not paused.",
    }
