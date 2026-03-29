"""FastAPI dependency injectors."""

from typing import Annotated

from fastapi import Depends
from sqlmodel import Session

from forgewatch_core.persistence.db import get_session

SessionDep = Annotated[Session, Depends(get_session)]
