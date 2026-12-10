from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.dependencies import AppSettings, CurrentUser, DatabaseSession, unauthorized
from app.core.security import create_access_token
from app.models import User
from app.schemas.auth import Token, UserCreate, UserRead
from app.services.auth import authenticate_user, create_user

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, session: DatabaseSession) -> User:
    return create_user(session, data)


@router.post("/login")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    response: Response,
    session: DatabaseSession,
    settings: AppSettings,
) -> Token:
    user = authenticate_user(session, form.username, form.password)
    if user is None:
        raise unauthorized()
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=create_access_token(user.id, settings))


@router.get("/me", response_model=UserRead)
def read_me(user: CurrentUser) -> User:
    return user
