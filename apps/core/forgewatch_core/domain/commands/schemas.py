from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from forgewatch_core.shared.enums import CommandSource, CommandStatus


class CommandLogResponse(BaseModel):
    id: str
    printer_id: str
    source: CommandSource
    command: str
    requested_by: Optional[str]
    status: CommandStatus
    result_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class CommandRequest(BaseModel):
    source: CommandSource = CommandSource.API
    requested_by: Optional[str] = None
