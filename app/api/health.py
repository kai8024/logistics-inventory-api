from typing import Literal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DatabaseSession

router = APIRouter(tags=["Monitoreo"])


@router.get("/health", responses={503: {"description": "Base de datos no disponible"}})
def health(session: DatabaseSession) -> dict[str, Literal["ok"]]:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Base de datos no disponible") from exc
    return {"status": "ok"}
