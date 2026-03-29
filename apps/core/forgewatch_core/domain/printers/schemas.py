from datetime import datetime
from typing import Optional

from pydantic import BaseModel, HttpUrl

from forgewatch_core.shared.enums import ConnectionState, KlippyState, PrintState


class PrinterCreate(BaseModel):
    name: str
    moonraker_url: str  # ws:// or http:// — we normalise internally
    api_token: Optional[str] = None
    webcam_snapshot_url: Optional[str] = None
    webcam_stream_url: Optional[str] = None
    enabled: bool = True
    tags: Optional[str] = None


class PrinterUpdate(BaseModel):
    name: Optional[str] = None
    moonraker_url: Optional[str] = None
    api_token: Optional[str] = None
    webcam_snapshot_url: Optional[str] = None
    webcam_stream_url: Optional[str] = None
    enabled: Optional[bool] = None
    tags: Optional[str] = None


class PrinterResponse(BaseModel):
    id: str
    name: str
    slug: str
    moonraker_url: str
    webcam_snapshot_url: Optional[str]
    webcam_stream_url: Optional[str]
    enabled: bool
    tags: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PrinterStateResponse(BaseModel):
    printer_id: str
    connection_state: ConnectionState
    klippy_state: KlippyState
    print_state: PrintState
    current_file: Optional[str]
    progress: float
    extruder_temp: float
    extruder_target: float
    bed_temp: float
    bed_target: float
    last_update_at: Optional[datetime]
    last_snapshot_at: Optional[datetime]
    anomaly_score: Optional[float]
    paused_by_system: bool

    model_config = {"from_attributes": True}


class PrinterWithStateResponse(PrinterResponse):
    state: Optional[PrinterStateResponse] = None
