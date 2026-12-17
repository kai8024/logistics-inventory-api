from typing import Annotated

from fastapi import Depends, HTTPException, Path, Query, Request, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_session
from app.core.security import read_access_token
from app.models import Role, User
from app.schemas.pagination import SearchPageParams

DatabaseSession = Annotated[Session, Depends(get_session)]
ResourceId = Annotated[int, Path(ge=1, le=2_147_483_647)]
SearchPagination = Annotated[SearchPageParams, Query()]
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


AppSettings = Annotated[Settings, Depends(get_settings)]


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales inválidas o token vencido",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    session: DatabaseSession,
    settings: AppSettings,
) -> User:
    if not token:
        raise unauthorized()
    try:
        user_id = read_access_token(token, settings)
    except (InvalidTokenError, ValueError) as exc:
        raise unauthorized() from exc
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_staff(user: CurrentUser) -> None:
    if user.role not in {Role.ADMIN, Role.OPERATOR}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Se requiere un rol interno")


def require_admin(user: CurrentUser) -> None:
    if user.role != Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Se requiere el rol admin")
