import pytest
from jwt import ExpiredSignatureError, InvalidSignatureError

from app.core.config import Settings
from app.core.database import database_url
from app.core.security import create_access_token, hash_password, read_access_token, verify_password


def test_password_hash_covers_entire_unicode_password() -> None:
    prefix = "á" * 40
    password_hash = hash_password(prefix + "a")

    assert password_hash != prefix + "a"
    assert verify_password(prefix + "a", password_hash)
    assert not verify_password(prefix + "b", password_hash)


def test_token_is_verified_with_configured_signing_key(settings: Settings) -> None:
    token = create_access_token(42, settings)
    other_settings = Settings(database_url="sqlite://", secret_key="a-different-test-signing-key-123456789")

    assert read_access_token(token, settings) == 42
    with pytest.raises(InvalidSignatureError):
        read_access_token(token, other_settings)


def test_expired_token_is_rejected(settings: Settings) -> None:
    expired_settings = settings.model_copy(update={"access_token_minutes": -1})

    with pytest.raises(ExpiredSignatureError):
        read_access_token(create_access_token(42, expired_settings), settings)


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_postgres_url_preserves_credentials_and_ssl_options(scheme: str) -> None:
    url = database_url(f"{scheme}://user:p%40ss@db.example.com/logistics?sslmode=require&channel_binding=require")

    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss"
    assert url.query == {"sslmode": "require", "channel_binding": "require"}
