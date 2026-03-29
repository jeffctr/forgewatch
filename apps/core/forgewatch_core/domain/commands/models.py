from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel

from forgewatch_core.shared.enums import CommandSource, CommandStatus
from forgewatch_core.shared.ids import new_id
from forgewatch_core.shared.time import utc_now


class CommandLog(SQLModel, table=True):
    __tablename__ = "command_logs"

    id: str = Field(default_factory=new_id, primary_key=True)
    printer_id: str = Field(foreign_key="printers.id", index=True)
    source: str  # CommandSource value
    command: str  # "pause" | "resume" | "cancel"
    requested_by: Optional[str] = Field(
        default=None
    )  # Telegram user ID or API token hint
    status: str = Field(default=CommandStatus.PENDING)
    result_message: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)
