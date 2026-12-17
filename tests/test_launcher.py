import io
import sys
from pathlib import Path

from app.demo_credentials import ensure_credentials, read_credentials
from launcher.core import ensure_configuration
from launcher.main import configure_console


def test_portable_configuration_is_created_once(tmp_path: Path, monkeypatch) -> None:
    ports = {8002: 8003, 5432: 5433}
    monkeypatch.setattr("launcher.core.available_port", lambda preferred: ports[preferred])
    ensure_configuration(tmp_path)
    config = tmp_path / ".env"
    initial = config.read_text(encoding="utf-8")
    assert "WEB_PORT=8003\n" in initial and "DB_PORT=5433\n" in initial
    assert "localhost:5433/logistics" in initial
    assert "replace-with-" not in initial
    ensure_configuration(tmp_path)
    assert config.read_text(encoding="utf-8") == initial


def test_demo_file_contains_three_distinct_reusable_accounts(tmp_path: Path) -> None:
    path = tmp_path / "credenciales_usuarios.txt"
    first = ensure_credentials(path)
    assert set(first) == {"admin", "operador", "cliente"}
    assert len({account.email for account in first.values()}) == 3
    assert len({account.password for account in first.values()}) == 3
    for account in first.values():
        assert len(account.password) >= 12
        assert account.password not in repr(account)
    with path.open(encoding="utf-8") as file:
        assert read_credentials(file) == first
    assert ensure_credentials(path) == first


def test_console_supports_unicode_docker_progress(monkeypatch) -> None:
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252", newline="\n")
    monkeypatch.setattr(sys, "stdout", stream)
    monkeypatch.setattr(sys, "stderr", None)
    configure_console()
    print("Compilación ━━━━━━ ✓")
    stream.flush()
    assert raw.getvalue().decode("utf-8") == "Compilación ━━━━━━ ✓\n"
