"""Well-known WebSocket event type strings."""


class WSEventType:
    PRINTER_STATE_UPDATED = "printer.state.updated"
    ALERT_CREATED = "alert.created"
    ALERT_UPDATED = "alert.updated"
    SNAPSHOT_CAPTURED = "snapshot.captured"
    COMMAND_RESULT = "command.result"
    HEARTBEAT = "heartbeat"
