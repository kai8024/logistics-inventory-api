"""Manage a local Docker Compose installation from the portable launcher."""

import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import webbrowser
from collections.abc import Callable
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from app import __version__
from app.demo_credentials import CREDENTIALS, ensure_credentials


class LauncherError(RuntimeError):
    pass


def installation_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def available_port(preferred: int) -> int:
    for port in range(preferred, preferred + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            try:
                listener.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def ensure_configuration(directory: Path) -> None:
    path = directory / ".env"
    if path.exists():
        return

    web_port = available_port(8002)
    database_port = available_port(5432)
    secret = secrets.token_urlsafe(48)
    configuration = (
        f"DATABASE_URL=postgresql://logistics:logistics_local@localhost:{database_port}/logistics\n"
        f"SECRET_KEY={secret}\n"
        f"WEB_PORT={web_port}\n"
        f"DB_PORT={database_port}\n"
    )
    try:
        with path.open("x", encoding="utf-8") as file:
            file.write(configuration)
    except FileExistsError:
        pass


def find_docker() -> str:
    executable = shutil.which("docker")
    if executable:
        return executable
    if os.name == "nt":
        for base in (os.environ.get("LOCALAPPDATA"), os.environ.get("ProgramFiles")):
            if base:
                for location in ("Programs/DockerDesktop/resources/bin/docker.exe", "Docker/Docker/resources/bin/docker.exe"):
                    candidate = Path(base) / location
                    if candidate.is_file():
                        return str(candidate)
    raise LauncherError("Instala Docker Desktop con Docker Compose v2 y vuelve a abrir el lanzador.")


class LocalLauncher:
    def __init__(self, directory: Path, notify: Callable[[str], None]) -> None:
        self.directory = directory
        self.notify = notify
        self.creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if not (directory / "docker-compose.yml").is_file():
            raise LauncherError("Extrae el ZIP completo y ejecuta el lanzador en la carpeta del proyecto.")
        self.docker = find_docker()
        self.compose = [self.docker, "compose", "--project-directory", str(directory), "--profile", "web"]

    def _capture(self, arguments: list[str], timeout: int = 15) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            arguments,
            cwd=self.directory,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=self.creationflags,
            timeout=timeout,
        )

    def _run(self, arguments: list[str], description: str, input_text: str | None = None) -> None:
        self.notify(description)
        with subprocess.Popen(
            arguments,
            cwd=self.directory,
            stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=self.creationflags,
        ) as process:
            if input_text is not None and process.stdin is not None:
                process.stdin.write(input_text)
                process.stdin.close()
            if process.stdout is not None:
                for line in process.stdout:
                    self.notify(line.rstrip())
            if process.wait() != 0:
                raise LauncherError(f"{description} La operación terminó con un error. Revisa el registro.")

    def _engine_running(self) -> bool:
        try:
            return self._capture([self.docker, "info", "--format", "{{.ServerVersion}}"], 8).returncode == 0
        except subprocess.TimeoutExpired:
            return False

    def _ensure_engine(self) -> None:
        if not self._engine_running():
            if os.name == "nt":
                self._run([self.docker, "desktop", "start", "--timeout", "120"], "Iniciando Docker Desktop…")
            if not self._engine_running():
                raise LauncherError("Abre Docker Desktop, espera a que termine de iniciar y vuelve a intentarlo.")
        if self._capture(self.compose + ["version"]).returncode != 0:
            raise LauncherError("El servicio requiere Docker Compose v2.")

    def url(self) -> str | None:
        if not self._engine_running():
            return None
        result = self._capture(self.compose + ["port", "web", "8000"])
        if result.returncode != 0:
            return None
        try:
            port = int(result.stdout.strip().splitlines()[0].rsplit(":", 1)[1])
            url = f"http://127.0.0.1:{port}"
            with urlopen(url + "/health", timeout=3) as response:
                if json.load(response).get("status") != "ok":
                    return None
            with urlopen(url + "/openapi.json", timeout=3) as response:
                spec = json.load(response)
                if "/dashboard" not in spec.get("paths", {}):
                    return None
            return url
        except (OSError, URLError, ValueError, IndexError):
            return None

    def start(self, open_browser: bool = True) -> str:
        ensure_configuration(self.directory)
        self._ensure_engine()
        self._run(
            self.compose + ["up", "-d", "--build", "--wait", "--wait-timeout", "180", "web"],
            "Preparando Nexo Logístico y PostgreSQL. El primer arranque puede tardar varios minutos…",
        )
        private_file = self.directory / CREDENTIALS
        ensure_credentials(private_file)
        self._run(
            self.compose + ["exec", "-T", "web", "python", "-m", "app.demo", "--stdin"],
            "Comprobando las tres cuentas de acceso…",
            input_text=private_file.read_text(encoding="utf-8"),
        )
        url = self.url()
        if url is None:
            raise LauncherError("La aplicación no respondió después del arranque.")
        self.notify(f"Nexo Logístico {__version__} disponible en {url}")
        if open_browser:
            webbrowser.open(url)
        return url

    def stop(self) -> None:
        if self._engine_running():
            self._run(self.compose + ["stop"], "Deteniendo Nexo Logístico y PostgreSQL…")
        self.notify("Servicios detenidos. Los datos de PostgreSQL se conservan.")

    def open_application(self) -> None:
        url = self.url()
        if url is None:
            raise LauncherError("Inicia Nexo Logístico antes de abrir el navegador.")
        webbrowser.open(url)

    def open_credentials(self) -> None:
        path = self.directory / CREDENTIALS
        if not path.is_file():
            raise LauncherError("Inicia la aplicación para generar las cuentas de acceso.")
        if os.name == "nt":
            os.startfile(path)
        else:
            webbrowser.open(path.as_uri())
