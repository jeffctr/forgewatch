from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel

from forgewatch_core.shared.enums import ConnectionState, KlippyState, PrintState
from forgewatch_core.shared.ids import new_id
from forgewatch_core.shared.time import utc_now


class Printer(SQLModel, table=True):
    __tablename__ = "printers"

    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(index=True)
    slug: str = Field(unique=True, index=True)
    moonraker_url: str  # e.g. ws://voron24.local/websocket
    api_token: Optional[str] = Field(default=None)
    webcam_snapshot_url: Optional[str] = Field(default=None)
    webcam_stream_url: Optional[str] = Field(default=None)
    enabled: bool = Field(default=True)
    tags: Optional[str] = Field(default=None)  # comma-separated
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class PrinterState(SQLModel, table=True):
    __tablename__ = "printer_states"

    printer_id: str = Field(foreign_key="printers.id", primary_key=True)
    printer_name: str = Field(default="")
    connection_state: str = Field(default=ConnectionState.DISCONNECTED)
    klippy_state: str = Field(default=KlippyState.DISCONNECTED)
    print_state: str = Field(default=PrintState.STANDBY)
    current_file: Optional[str] = Field(default=None)
    progress: float = Field(default=0.0)
    extruder_temp: float = Field(default=0.0)
    extruder_target: float = Field(default=0.0)
    bed_temp: float = Field(default=0.0)
    bed_target: float = Field(default=0.0)
    last_update_at: Optional[datetime] = Field(default=None)
    last_snapshot_at: Optional[datetime] = Field(default=None)
    anomaly_score: Optional[float] = Field(default=None)
    paused_by_system: bool = Field(default=False)
