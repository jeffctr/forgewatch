from typing import Optional

from sqlmodel import Session, select

from forgewatch_core.domain.printers.models import Printer, PrinterState
from forgewatch_core.domain.printers.schemas import PrinterCreate, PrinterUpdate
from forgewatch_core.shared.ids import new_id, slug_from_name
from forgewatch_core.shared.time import utc_now


class PrinterRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, data: PrinterCreate) -> Printer:
        printer = Printer(
            id=new_id(),
            name=data.name,
            slug=slug_from_name(data.name),
            moonraker_url=data.moonraker_url,
            api_token=data.api_token,
            webcam_snapshot_url=data.webcam_snapshot_url,
            webcam_stream_url=data.webcam_stream_url,
            enabled=data.enabled,
            tags=data.tags,
        )
        self._session.add(printer)
        state = PrinterState(printer_id=printer.id)
        self._session.add(state)
        self._session.commit()
        self._session.refresh(printer)
        return printer

    def get_by_id(self, printer_id: str) -> Optional[Printer]:
        return self._session.get(Printer, printer_id)

    def get_by_slug(self, slug: str) -> Optional[Printer]:
        return self._session.exec(select(Printer).where(Printer.slug == slug)).first()

    def list_all(self, enabled_only: bool = False) -> list[Printer]:
        stmt = select(Printer)
        if enabled_only:
            stmt = stmt.where(Printer.enabled == True)  # noqa: E712
        return list(self._session.exec(stmt).all())

    def update(self, printer_id: str, data: PrinterUpdate) -> Optional[Printer]:
        printer = self.get_by_id(printer_id)
        if not printer:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(printer, field, value)
        printer.updated_at = utc_now()
        self._session.add(printer)
        self._session.commit()
        self._session.refresh(printer)
        return printer

    def delete(self, printer_id: str) -> bool:
        printer = self.get_by_id(printer_id)
        if not printer:
            return False
        self._session.delete(printer)
        self._session.commit()
        return True

    def get_state(self, printer_id: str) -> Optional[PrinterState]:
        return self._session.get(PrinterState, printer_id)

    def upsert_state(self, state: PrinterState) -> PrinterState:
        existing = self._session.get(PrinterState, state.printer_id)
        if existing:
            for field in PrinterState.model_fields:
                if field != "printer_id":
                    setattr(existing, field, getattr(state, field))
            self._session.add(existing)
        else:
            self._session.add(state)
        self._session.commit()
        return existing or state
