from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app.api.auth import router as auth_router
from app.core.config import Settings
from app.core.database import make_engine
from app.models import Base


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

    application = FastAPI(title="API de Gestión Logística e Inventario", lifespan=lifespan)
    application.include_router(auth_router)
    return application


app = create_app()
