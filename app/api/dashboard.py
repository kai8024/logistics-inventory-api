from fastapi import APIRouter

from app.api.dependencies import CurrentUser, DatabaseSession
from app.schemas.dashboard import DashboardRead
from app.services.dashboard import get_dashboard

router = APIRouter(tags=["Panel de control"])


@router.get("/dashboard", response_model=DashboardRead)
def dashboard(session: DatabaseSession, user: CurrentUser) -> DashboardRead:
    return get_dashboard(session, user)
