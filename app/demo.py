"""Provision the three demonstration accounts from a private local text file."""

import argparse
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import make_engine
from app.core.security import verify_password
from app.demo_credentials import CREDENTIALS, SECTIONS, DemoAccount, ensure_credentials, read_credentials
from app.models import Base, Role, User
from app.schemas.auth import UserCreate
from app.services.auth import create_user

ROLE_NAMES = {Role(role): name for role, name in SECTIONS.items()}


def read_or_create_credentials() -> dict[Role, UserCreate]:
    return validate_credentials(ensure_credentials())


def validate_credentials(accounts: dict[str, DemoAccount]) -> dict[Role, UserCreate]:
    return {
        Role(role): UserCreate(email=account.email, password=account.password)
        for role, account in accounts.items()
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdin", action="store_true", help="Leer el archivo de credenciales por entrada estándar")
    args = parser.parse_args()
    credentials = validate_credentials(read_credentials(sys.stdin)) if args.stdin else read_or_create_credentials()
    engine = make_engine(Settings().database_url)
    try:
        Base.metadata.create_all(bind=engine)
        with Session(engine) as session:
            for role, data in credentials.items():
                user = session.scalar(select(User).where(User.email == data.email))
                if user is None:
                    create_user(session, data, role)
                elif user.role != role or not verify_password(data.password.get_secret_value(), user.password_hash):
                    raise RuntimeError(f"La cuenta {data.email} ya existe con otras credenciales")
    finally:
        engine.dispose()
    print("Las tres cuentas de demostración están disponibles.")
    if not args.stdin:
        print(f"Archivo: {CREDENTIALS.resolve()}")


if __name__ == "__main__":
    main()
