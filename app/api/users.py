from fastapi import APIRouter, Depends, status

from app.api.dependencies import DatabaseSession, SearchPagination, require_admin
from app.models import User
from app.schemas.auth import ManagedUserCreate, UserRead
from app.schemas.pagination import Page
from app.services.auth import create_user, list_users

router = APIRouter(prefix="/users", tags=["Usuarios"], dependencies=[Depends(require_admin)])


@router.get("", response_model=Page[UserRead])
def read_users(session: DatabaseSession, params: SearchPagination) -> Page[UserRead]:
    return list_users(session, params)


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def add_user(data: ManagedUserCreate, session: DatabaseSession) -> User:
    return create_user(session, data, data.role)
