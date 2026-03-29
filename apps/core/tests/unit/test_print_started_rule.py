import pytest

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.print_started import PrintStartedRule
from forgewatch_core.shared.enums import AlertType, PrintState


@pytest.mark.asyncio
async def test_print_started_rule_fires_when_print_enters_printing() -> None:
    rule = PrintStartedRule()
    state = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.PRINTING,
        current_file="cube.gcode",
    )

    result = await rule.evaluate(state)

    assert result is not None
    assert result.alert_type == AlertType.PRINT_STARTED
    assert result.title == "Print started"
    assert result.message == "Print started on voron24: cube.gcode."


@pytest.mark.asyncio
async def test_print_started_rule_does_not_repeat_while_already_printing() -> None:
    rule = PrintStartedRule()
    printing = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.PRINTING,
        current_file="cube.gcode",
    )
    standby = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        print_state=PrintState.STANDBY,
    )

    first = await rule.evaluate(printing)
    second = await rule.evaluate(printing)
    reset = await rule.evaluate(standby)
    third = await rule.evaluate(printing)

    assert first is not None
    assert second is None
    assert reset is None
    assert third is not None
