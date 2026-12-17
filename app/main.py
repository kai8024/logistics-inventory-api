from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker

from app import __version__
from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router
from app.api.orders import router as orders_router
from app.api.products import router as products_router
from app.api.users import router as users_router
from app.core.config import Settings
from app.core.database import make_engine
from app.core.errors import register_error_handlers
from app.models import Base

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = settings if settings is not None else Settings()
        engine = make_engine(application.state.settings.database_url)
        try:
            Base.metadata.create_all(bind=engine)
            application.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
            yield
        finally:
            engine.dispose()

    application = FastAPI(title="API de Gestión Logística e Inventario", version=__version__, lifespan=lifespan)
    register_error_handlers(application)
    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(products_router)
    application.include_router(orders_router)
    application.include_router(dashboard_router)
    application.include_router(users_router)
    if (FRONTEND_DIST / "index.html").is_file():
        application.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
    return application


app = create_app()
