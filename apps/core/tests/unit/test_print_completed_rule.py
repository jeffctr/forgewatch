import pytest

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.print_completed import PrintCompletedRule
from forgewatch_core.shared.enums import AlertType, PrintState


@pytest.mark.asyncio
async def test_print_completed_rule_fires_when_print_enters_complete() -> None:
    rule = PrintCompletedRule()
    printing = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.PRINTING,
        current_file="cube.gcode",
    )
    complete = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.COMPLETE,
        current_file="cube.gcode",
    )

    first = await rule.evaluate(printing)
    second = await rule.evaluate(complete)

    assert first is None
    assert second is not None
    assert second.alert_type == AlertType.PRINT_COMPLETED
    assert second.title == "Print completed"
    assert second.message == "Print completed on *voron24*: cube.gcode."


@pytest.mark.asyncio
async def test_print_completed_rule_does_not_repeat_while_already_complete() -> None:
    rule = PrintCompletedRule()
    printing = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.PRINTING,
        current_file="cube.gcode",
    )
    complete = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.COMPLETE,
        current_file="cube.gcode",
    )
    standby = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.STANDBY,
    )

    await rule.evaluate(printing)
    first = await rule.evaluate(complete)
    second = await rule.evaluate(complete)
    reset = await rule.evaluate(standby)
    third = await rule.evaluate(complete)

    assert first is not None
    assert second is None
    assert reset is None
    assert third is None
