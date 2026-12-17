"""Start an isolated database and exercise the built frontend in Playwright."""

import argparse
import os
import secrets
import socket
import subprocess
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import httpx
import uvicorn
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import database_url, make_engine
from app.main import create_app
from app.models import Base, Role
from app.schemas.auth import UserCreate
from app.services.auth import create_user


@contextmanager
def test_database(postgres: bool) -> Iterator[str]:
    if not postgres:
        with TemporaryDirectory(prefix="nexo-web-test-") as directory:
            yield f"sqlite:///{(Path(directory) / 'test.db').as_posix()}"
        return

    url = database_url(Settings().database_url)
    if url.get_backend_name() != "postgresql":
        raise RuntimeError("--postgres requires a PostgreSQL DATABASE_URL")
    engine = make_engine(url.render_as_string(hide_password=False))
    schema = "webtest_" + uuid4().hex
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        try:
            isolated_url = url.update_query_dict({"options": f"-csearch_path={schema}"})
            yield isolated_url.render_as_string(hide_password=False)
        finally:
            with engine.begin() as connection:
                connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    finally:
        engine.dispose()


def test_environment(settings: Settings) -> dict[str, str]:
    env = dict(os.environ)
    env.pop("NO_COLOR", None)
    engine = make_engine(settings.database_url)
    try:
        Base.metadata.create_all(bind=engine)
        with Session(engine) as session:
            for label, role in (("ADMIN", Role.ADMIN), ("OPERATOR", Role.OPERATOR), ("CLIENT", Role.CLIENT)):
                email = f"{label.lower()}@example.com"
                password = secrets.token_urlsafe(24)
                create_user(session, UserCreate(email=email, password=password), role)
                env[f"E2E_{label}_EMAIL"] = email
                env[f"E2E_{label}_PASSWORD"] = password
    finally:
        engine.dispose()
    return env


def run(settings: Settings) -> None:
    frontend = Path(__file__).resolve().parent.parent / "frontend"
    if not (frontend / "dist" / "index.html").is_file():
        raise RuntimeError("Build frontend first with npm run build")
    env = test_environment(settings)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        env["E2E_URL"] = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(create_app(settings), log_level="warning"))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]})
        worker.start()
        try:
            for _ in range(60):
                try:
                    if httpx.get(env["E2E_URL"] + "/health", timeout=2).status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.25)
            else:
                raise RuntimeError("Test server failed to start")
            cli = frontend / "node_modules" / "@playwright" / "test" / "cli.js"
            subprocess.run(["node", str(cli), "test"], cwd=frontend, env=env, check=True)
        finally:
            server.should_exit = True
            worker.join(timeout=10)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--postgres", action="store_true", help="Use a temporary schema in the configured PostgreSQL database")
    args = parser.parse_args()
    with test_database(args.postgres) as url:
        run(Settings(database_url=url, secret_key=secrets.token_urlsafe(48)))


if __name__ == "__main__":
    main()
