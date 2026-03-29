"""Normalize raw Moonraker object updates into internal dataclasses."""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class PrinterStateUpdate:
    """Partial state update from a Moonraker notification."""

    printer_id: str

    # webhooks
    klippy_state: Optional[str] = None

    # print_stats
    print_state: Optional[str] = None
    current_file: Optional[str] = None
    print_duration: Optional[float] = None
    filament_used: Optional[float] = None

    # virtual_sdcard
    progress: Optional[float] = None

    # extruder
    extruder_temp: Optional[float] = None
    extruder_target: Optional[float] = None

    # heater_bed
    bed_temp: Optional[float] = None
    bed_target: Optional[float] = None

    # pause_resume
    is_paused: Optional[bool] = None


def parse_status_update(printer_id: str, status: dict[str, Any]) -> PrinterStateUpdate:
    """Extract known fields from a Moonraker status dict."""
    update = PrinterStateUpdate(printer_id=printer_id)

    if webhooks := status.get("webhooks"):
        update.klippy_state = webhooks.get("state")

    if print_stats := status.get("print_stats"):
        update.print_state = print_stats.get("state")
        update.current_file = print_stats.get("filename")
        update.print_duration = print_stats.get("print_duration")
        update.filament_used = print_stats.get("filament_used")

    if vsd := status.get("virtual_sdcard"):
        raw_progress = vsd.get("progress")
        if raw_progress is not None:
            update.progress = float(raw_progress)

    if extruder := status.get("extruder"):
        update.extruder_temp = extruder.get("temperature")
        update.extruder_target = extruder.get("target")

    if bed := status.get("heater_bed"):
        update.bed_temp = bed.get("temperature")
        update.bed_target = bed.get("target")

    if pause_resume := status.get("pause_resume"):
        update.is_paused = pause_resume.get("is_paused")

    return update
