from typing import Optional

from sqlmodel import Session, select

from forgewatch_core.domain.commands.models import CommandLog
from forgewatch_core.shared.enums import CommandStatus
from forgewatch_core.shared.time import utc_now


class CommandRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, command: CommandLog) -> CommandLog:
        self._session.add(command)
        self._session.commit()
        self._session.refresh(command)
        return command

    def get_by_id(self, command_id: str) -> Optional[CommandLog]:
        return self._session.get(CommandLog, command_id)

    def list_for_printer(self, printer_id: str, limit: int = 50) -> list[CommandLog]:
        return list(
            self._session.exec(
                select(CommandLog)
                .where(CommandLog.printer_id == printer_id)
                .order_by(CommandLog.created_at.desc())  # type: ignore[arg-type]
                .limit(limit)
            ).all()
        )

    def mark_result(self, command_id: str, status: CommandStatus, message: str) -> None:
        cmd = self.get_by_id(command_id)
        if cmd:
            cmd.status = status
            cmd.result_message = message
            self._session.add(cmd)
            self._session.commit()
