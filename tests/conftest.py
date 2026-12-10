from collections.abc import AsyncIterator, Callable

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.security import create_access_token
from app.main import create_app
from app.models import Role, User


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="sqlite://",
        secret_key="test-key-solo-para-la-suite-de-pruebas",
        _env_file=None,
    )


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
async def client(app: FastAPI, anyio_backend: str) -> AsyncIterator[AsyncClient]:
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as http:
            yield http


@pytest.fixture
def authorize(app: FastAPI, settings: Settings, client: AsyncClient) -> Callable[[Role], dict[str, str]]:
    account_number = 0

    def headers(role: Role) -> dict[str, str]:
        nonlocal account_number
        account_number += 1
        with app.state.session_factory.begin() as session:
            user = User(email=f"user{account_number}@example.com", password_hash="unused-in-tests", role=role)
            session.add(user)
            session.flush()
            token = create_access_token(user.id, settings)
        return {"Authorization": f"Bearer {token}"}

    return headers


@pytest.fixture
async def product(client: AsyncClient, authorize: Callable) -> dict:
    response = await client.post(
        "/products",
        headers=authorize(Role.ADMIN),
        json={"sku": "BOX-01", "name": "Caja", "stock": 5},
    )
    assert response.status_code == 201
    return response.json()
