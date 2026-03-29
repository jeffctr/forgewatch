import pytest

from forgewatch_core.domain.printers.models import PrinterState
from forgewatch_core.engine.rules.connection_lost import ConnectionLostRule
from forgewatch_core.engine.rules.connection_restored import ConnectionRestoredRule
from forgewatch_core.shared.enums import AlertType, ConnectionState


@pytest.mark.asyncio
async def test_connection_lost_rule_only_fires_after_a_connected_session() -> None:
    rule = ConnectionLostRule()
    connecting = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        connection_state=ConnectionState.CONNECTING,
    )
    connected = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        connection_state=ConnectionState.CONNECTED,
    )
    reconnecting = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        connection_state=ConnectionState.RECONNECTING,
    )

    initial = await rule.evaluate(connecting)
    first_disconnect = await rule.evaluate(reconnecting)
    steady_disconnect = await rule.evaluate(reconnecting)
    reset = await rule.evaluate(connected)
    second_disconnect = await rule.evaluate(reconnecting)

    assert initial is None
    assert first_disconnect is None
    assert steady_disconnect is None
    assert reset is None
    assert second_disconnect is not None
    assert second_disconnect.alert_type == AlertType.PRINTER_DISCONNECTED


@pytest.mark.asyncio
async def test_connection_restored_rule_only_fires_on_reconnect_transition() -> None:
    rule = ConnectionRestoredRule()
    connected = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        connection_state=ConnectionState.CONNECTED,
    )
    reconnecting = PrinterState(
        printer_id="printer-1",
        printer_name="voron24",
        connection_state=ConnectionState.RECONNECTING,
    )

    initial = await rule.evaluate(connected)
    disconnected = await rule.evaluate(reconnecting)
    restored = await rule.evaluate(connected)
    repeated = await rule.evaluate(connected)

    assert initial is None
    assert disconnected is None
    assert restored is not None
    assert restored.alert_type == AlertType.PRINTER_RECONNECTED
    assert repeated is None
