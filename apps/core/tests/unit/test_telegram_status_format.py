from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.integrations.telegram.handlers import (
    _fmt_state,
    _fmt_status_overview,
    _status_emoji,
)
from forgewatch_core.shared.enums import ConnectionState, KlippyState, PrintState


def test_status_emoji_mapping_matches_requested_design() -> None:
    healthy = PrinterState(
        printer_id="p1",
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=PrintState.STANDBY,
    )
    printing = PrinterState(
        printer_id="p2",
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=PrintState.PRINTING,
    )
    paused = PrinterState(
        printer_id="p3",
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=PrintState.PAUSED,
    )
    disconnected = PrinterState(
        printer_id="p4",
        connection_state=ConnectionState.DISCONNECTED,
        klippy_state=KlippyState.DISCONNECTED,
        print_state=PrintState.STANDBY,
    )
    warning = PrinterState(
        printer_id="p5",
        connection_state=ConnectionState.RECONNECTING,
        klippy_state=KlippyState.STARTUP,
        print_state=PrintState.STANDBY,
    )

    assert _status_emoji(healthy) == "🟢"
    assert _status_emoji(printing) == "🖨️"
    assert _status_emoji(paused) == "⏸️"
    assert _status_emoji(disconnected) == "🔴"
    assert _status_emoji(warning) == "⚠️"


def test_status_overview_matches_requested_layout() -> None:
    idle = PrinterState(
        printer_id="p1",
        printer_name="voron24",
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=PrintState.STANDBY,
        extruder_temp=32.2,
        extruder_target=0.0,
        bed_temp=30.9,
        bed_target=0.0,
    )
    printing = PrinterState(
        printer_id="p2",
        printer_name="voron02",
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=PrintState.PRINTING,
        current_file="Retainer_Bracket_0.2mm_PLA.gcode",
        progress=0.15,
        extruder_temp=205.1,
        extruder_target=205.0,
        bed_temp=70.0,
        bed_target=70.0,
    )

    message = _fmt_status_overview([idle, printing], alert_count=0)

    assert message == (
        "Total: 2 | Printing: 1 | Idle: 1 | Alerts: 0\n\n"
        "🟢 *voron24*\n"
        "  Connection: `connected`\n"
        "  Klippy: `ready`\n"
        "  Print: `standby`\n"
        "  Extruder: `32.2°C` / `0.0°C`\n"
        "  Bed: `30.9°C` / `0.0°C`\n\n"
        "🖨️ *voron02*\n"
        "  Connection: `connected`\n"
        "  Klippy: `ready`\n"
        "  Print: `printing`\n"
        "  File: `Retainer_Bracket_0.2mm_PLA.gcode`\n"
        "  Progress: `15%`\n"
        "  Extruder: `205.1°C` / `205.0°C`\n"
        "  Bed: `70.0°C` / `70.0°C`"
    )


def test_single_printer_state_uses_new_plain_text_layout() -> None:
    state = PrinterState(
        printer_id="p1",
        printer_name="voron24",
        connection_state=ConnectionState.CONNECTED,
        klippy_state=KlippyState.READY,
        print_state=PrintState.STANDBY,
        extruder_temp=32.2,
        extruder_target=0.0,
        bed_temp=30.9,
        bed_target=0.0,
    )

    assert _fmt_state(state) == (
        "🟢 *voron24*\n"
        "  Connection: `connected`\n"
        "  Klippy: `ready`\n"
        "  Print: `standby`\n"
        "  Extruder: `32.2°C` / `0.0°C`\n"
        "  Bed: `30.9°C` / `0.0°C`"
    )
