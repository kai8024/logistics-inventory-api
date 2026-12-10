import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import make_engine
from app.core.errors import ConflictError
from app.models import Role
from app.schemas.auth import UserCreate
from app.services.auth import create_user


def main() -> None:
    parser = argparse.ArgumentParser(description="Crea una cuenta interna en una base inicializada")
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", choices=[Role.ADMIN.value, Role.OPERATOR.value], required=True)
    args = parser.parse_args()

    password = getpass("Contraseña: ")
    if password != getpass("Confirma la contraseña: "):
        parser.error("Las contraseñas no coinciden")
    try:
        data = UserCreate(email=args.email, password=password)
    except ValidationError:
        parser.error("Usa un correo válido y una contraseña de 12 a 128 caracteres")

    engine = make_engine(Settings().database_url)
    try:
        with Session(engine) as session:
            create_user(session, data, Role(args.role))
    except ConflictError as exc:
        parser.error(exc.detail)
    finally:
        engine.dispose()
    print(f"Cuenta {args.role} creada para {data.email}")


if __name__ == "__main__":
    main()
