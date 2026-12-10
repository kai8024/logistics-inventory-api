import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import verify_password
from app.models import User

pytestmark = pytest.mark.anyio

ACCOUNT = {"email": "Cliente@example.com", "password": "contraseña de prueba 123"}


async def test_register_creates_a_client_and_stores_only_the_hash(
    client: AsyncClient, app: FastAPI
) -> None:
    response = await client.post("/auth/register", json=ACCOUNT)

    assert response.status_code == 201
    assert response.json()["email"] == "cliente@example.com"
    assert response.json()["role"] == "cliente"
    assert set(response.json()) == {"id", "email", "role", "created_at"}
    with app.state.session_factory() as session:
        user = session.scalar(select(User))
        assert user.password_hash != ACCOUNT["password"]
        assert verify_password(ACCOUNT["password"], user.password_hash)


async def test_registration_rejects_duplicate_emails_and_role_injection(client: AsyncClient) -> None:
    role_attempt = await client.post("/auth/register", json={**ACCOUNT, "role": "admin"})
    assert role_attempt.status_code == 422
    assert role_attempt.json()["code"] == "validation_error"
    assert (await client.post("/auth/register", json=ACCOUNT)).status_code == 201

    duplicate = await client.post("/auth/register", json={**ACCOUNT, "email": "CLIENTE@example.com"})
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "email_already_registered"


async def test_validation_response_omits_password_input(client: AsyncClient) -> None:
    response = await client.post("/auth/register", json={**ACCOUNT, "password": "secret"})

    assert response.status_code == 422
    issue = response.json()["detail"][0]
    assert issue["loc"] == ["body", "password"]
    assert set(issue) == {"loc", "type", "msg"}
    assert "secret" not in response.text


async def test_login_issues_a_bearer_token_accepted_by_me(client: AsyncClient) -> None:
    registration = await client.post("/auth/register", json=ACCOUNT)
    credentials = {"username": ACCOUNT["email"], "password": ACCOUNT["password"], "grant_type": "password"}

    login = await client.post("/auth/login", data=credentials)

    assert login.status_code == 200
    assert login.headers["Cache-Control"] == "no-store"
    assert login.json()["token_type"] == "bearer"
    profile = await client.get("/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert profile.status_code == 200
    assert profile.json() == registration.json()


async def test_bad_login_and_bad_token_return_401(client: AsyncClient) -> None:
    assert (await client.post("/auth/register", json=ACCOUNT)).status_code == 201
    responses = [
        await client.post("/auth/login", data={"username": ACCOUNT["email"], "password": "incorrecta"}),
        await client.post("/auth/login", data={"username": "missing@example.com", "password": "incorrecta"}),
        await client.get("/auth/me"),
        await client.get("/auth/me", headers={"Authorization": "Bearer invalid-token"}),
    ]

    for response in responses:
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
        assert response.json()["code"] == "unauthorized"
