class ForgeWatchError(Exception):
    """Base exception for all ForgeWatch errors."""


class PrinterNotFoundError(ForgeWatchError):
    def __init__(self, printer_id: str) -> None:
        super().__init__(f"Printer not found: {printer_id}")
        self.printer_id = printer_id


class PrinterNotConnectedError(ForgeWatchError):
    def __init__(self, printer_id: str) -> None:
        super().__init__(f"Printer is not connected: {printer_id}")
        self.printer_id = printer_id


class CommandError(ForgeWatchError):
    def __init__(self, message: str, printer_id: str | None = None) -> None:
        super().__init__(message)
        self.printer_id = printer_id


class CommandNotAllowedError(CommandError):
    pass


class MoonrakerError(ForgeWatchError):
    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


class ConfigError(ForgeWatchError):
    pass
