"""Build the Windows x64 launchers and a versioned portable ZIP."""

import hashlib
import os
import platform
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from app import __version__

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "release" / f"v{__version__}"


def run(command: list[str], cwd: Path = ROOT) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def build_executable(name: str, mode: str) -> Path:
    build = OUTPUT / ".build" / name
    build.mkdir(parents=True, exist_ok=True)
    run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", mode,
        "--name", name, "--distpath", str(OUTPUT), "--workpath", str(build),
        "--specpath", str(build), "--paths", str(ROOT), str(ROOT / "launcher" / "main.py"),
    ])
    return OUTPUT / f"{name}.exe"


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main() -> None:
    if os.name != "nt" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise RuntimeError("This release must be built on Windows x64")

    tracked_changes = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    if tracked_changes.strip():
        raise RuntimeError("Commit the source changes before building the release")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    run(["npm.cmd", "ci", "--no-audit", "--no-fund"], ROOT / "frontend")
    run(["npm.cmd", "run", "build"], ROOT / "frontend")
    gui = build_executable("NexoLogistico", "--windowed")
    cli = build_executable("NexoLogistico-CLI", "--console")

    prefix = f"Nexo-Logistico-v{__version__}/"
    package = OUTPUT / f"Nexo-Logistico-v{__version__}-windows-x64.zip"
    run(["git", "archive", "--format=zip", f"--prefix={prefix}", f"--output={package}", "HEAD"])
    with ZipFile(package, "a", compression=ZIP_DEFLATED) as archive:
        for executable in (gui, cli):
            archive.write(executable, prefix + executable.name)
        frontend = ROOT / "frontend" / "dist"
        for asset in sorted(frontend.rglob("*")):
            if asset.is_file():
                archive.write(asset, prefix + asset.relative_to(ROOT).as_posix())
        for name in archive.namelist():
            if Path(name).name in {".env", "credenciales_usuarios.txt", "nexo-lanzador.log"}:
                raise RuntimeError(f"Private file found in release archive: {name}")

    files = (gui, cli, package)
    checksums = OUTPUT / "SHA256SUMS.txt"
    checksums.write_text("".join(f"{digest(path)}  {path.name}\n" for path in files), encoding="ascii")
    for file in (*files, checksums):
        print(f"{file.name}: {file.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
