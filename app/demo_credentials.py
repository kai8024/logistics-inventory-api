"""Read and generate the private demonstration credentials using only the standard library."""

from configparser import ConfigParser
from dataclasses import dataclass, field
from pathlib import Path
from secrets import token_hex, token_urlsafe
from typing import TextIO

CREDENTIALS = Path("credenciales_usuarios.txt")
SECTIONS = {"admin": "Administrador", "operador": "Operador", "cliente": "Cliente"}


@dataclass(frozen=True)
class DemoAccount:
    email: str
    password: str = field(repr=False)


def new_config() -> ConfigParser:
    config = ConfigParser(interpolation=None)
    config.optionxform = str
    return config


def read_credentials(source: TextIO) -> dict[str, DemoAccount]:
    config = new_config()
    config.read_file(source)
    return {
        role: DemoAccount(email=config[name]["Usuario"], password=config[name]["Contraseña"])
        for role, name in SECTIONS.items()
    }


def ensure_credentials(path: Path = CREDENTIALS) -> dict[str, DemoAccount]:
    if not path.exists():
        config = new_config()
        suffix = token_hex(3)
        for role, name in SECTIONS.items():
            config[name] = {
                "Usuario": f"{role}.demo.{suffix}@example.com",
                "Contraseña": token_urlsafe(24),
            }
        try:
            with path.open("x", encoding="utf-8") as file:
                file.write("# Nexo Logístico - Cuentas de demostración privadas\n\n")
                config.write(file)
        except FileExistsError:
            pass

    with path.open(encoding="utf-8") as file:
        return read_credentials(file)
