from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.core.config import Settings

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "logistics-inventory-api"
password_context = CryptContext(schemes=["bcrypt_sha256"])


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def create_access_token(user_id: int, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "iss": JWT_ISSUER,
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_minutes),
        },
        settings.secret_key.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )


def read_access_token(token: str, settings: Settings) -> int:
    payload = jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        options={"require": ["sub", "iss", "iat", "exp"]},
    )
    user_id = int(payload["sub"])
    if not 1 <= user_id <= 2_147_483_647:
        raise ValueError("Identificador de usuario inválido")
    return user_id
