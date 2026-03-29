from enum import StrEnum


class ConnectionState(StrEnum):
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    RECONNECTING = "reconnecting"


class KlippyState(StrEnum):
    READY = "ready"
    STARTUP = "startup"
    SHUTDOWN = "shutdown"
    DISCONNECTED = "disconnected"
    ERROR = "error"


class PrintState(StrEnum):
    STANDBY = "standby"
    PRINTING = "printing"
    PAUSED = "paused"
    COMPLETE = "complete"
    CANCELLED = "cancelled"
    ERROR = "error"


class AlertSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertStatus(StrEnum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class CommandSource(StrEnum):
    TELEGRAM = "telegram"
    DESKTOP = "desktop"
    API = "api"
    SYSTEM = "system"


class CommandStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class AlertType(StrEnum):
    PRINTER_DISCONNECTED = "printer_disconnected"
    PRINTER_RECONNECTED = "printer_reconnected"
    KLIPPY_ERROR = "klippy_error"
    KLIPPY_SHUTDOWN = "klippy_shutdown"
    PRINT_PAUSED = "print_paused"
    PRINT_CANCELLED = "print_cancelled"
    PRINT_STARTED = "print_started"
    PRINT_COMPLETED = "print_completed"
    STALLED_PROGRESS = "stalled_progress"
    TEMP_DRIFT_EXTRUDER = "temp_drift_extruder"
    TEMP_DRIFT_BED = "temp_drift_bed"
    WEBCAM_UNAVAILABLE = "webcam_unavailable"
    IMAGE_ANOMALY = "image_anomaly"
