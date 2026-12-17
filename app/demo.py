"""Provision the three demonstration accounts from a private local text file."""

from configparser import ConfigParser
from pathlib import Path
from secrets import token_hex, token_urlsafe

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import make_engine
from app.core.security import verify_password
from app.models import Base, Role, User
from app.schemas.auth import UserCreate
from app.services.auth import create_user

CREDENTIALS = Path("credenciales_usuarios.txt")
ROLE_NAMES = {Role.ADMIN: "Administrador", Role.OPERATOR: "Operador", Role.CLIENT: "Cliente"}


def read_or_create_credentials() -> dict[Role, UserCreate]:
    config = ConfigParser(interpolation=None)
    config.optionxform = str
    if CREDENTIALS.exists():
        with CREDENTIALS.open(encoding="utf-8") as file:
            config.read_file(file)
    else:
        suffix = token_hex(3)
        for role, name in ROLE_NAMES.items():
            config[name] = {
                "Usuario": f"{role.value}.demo.{suffix}@example.com",
                "Contraseña": token_urlsafe(24),
            }
        with CREDENTIALS.open("x", encoding="utf-8") as file:
            file.write("# Nexo Logístico - Cuentas de demostración privadas\n\n")
            config.write(file)

    return {
        role: UserCreate(email=config[name]["Usuario"], password=config[name]["Contraseña"])
        for role, name in ROLE_NAMES.items()
    }


def main() -> None:
    credentials = read_or_create_credentials()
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
    print(f"Las tres cuentas de demostración están disponibles. Archivo: {CREDENTIALS.resolve()}")


if __name__ == "__main__":
    main()
