import os
from pathlib import Path

from sqlmodel import SQLModel, create_engine, Session

from forgewatch_core.config.settings import get_settings


def _get_engine():
    settings = get_settings()
    db_url = settings.database_url

    # Ensure the data directory exists for SQLite
    if db_url.startswith("sqlite"):
        db_path = db_url.replace("sqlite:///", "").replace("sqlite://", "")
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    return create_engine(db_url, connect_args=connect_args, echo=False)


engine = _get_engine()


def create_db_and_tables() -> None:
    # Import all models so SQLModel metadata is populated before create_all
    import forgewatch_core.domain.printers.models  # noqa: F401
    import forgewatch_core.domain.alerts.models  # noqa: F401
    import forgewatch_core.domain.commands.models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
