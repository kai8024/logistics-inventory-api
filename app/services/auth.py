from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.core.security import hash_password, password_context, verify_password
from app.models import Role, User
from app.schemas.auth import UserCreate, UserRead
from app.schemas.pagination import Page, SearchPageParams
from app.services.pagination import paginate


def create_user(session: Session, data: UserCreate, role: Role = Role.CLIENT) -> User:
    email = data.email.casefold()
    user = User(email=email, password_hash=hash_password(data.password.get_secret_value()), role=role)
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if session.scalar(select(User.id).where(User.email == email)) is not None:
            raise ConflictError("email_already_registered", "El correo ya está registrado") from exc
        raise
    return user


def authenticate_user(session: Session, username: str, password: str) -> User | None:
    email = username.strip().casefold()
    if len(email) > 320 or len(password) > 128 or "\0" in email:
        return None

    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        password_context.dummy_verify()
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def list_users(session: Session, params: SearchPageParams) -> Page[UserRead]:
    query = select(User).order_by(User.id)
    if params.search:
        query = query.where(User.email.icontains(params.search, autoescape=True))
    return paginate(session, query, params, UserRead)
