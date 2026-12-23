"""Install only the isolated Windows sync runtime, never during a hook."""
import platform
import subprocess
import sys
import venv
from pathlib import Path


def ensure_venv(state):
    if (sys.platform != "win32" or platform.machine().lower() != "amd64"
            or not (3, 11) <= sys.version_info[:2] <= (3, 14)):
        raise ValueError("Use Windows x64 CPython 3.11-3.14.")
    folder = state / "venv"
    python = folder / "Scripts/python.exe"
    if folder.resolve() != folder or python.resolve() != python:
        raise ValueError("Refusing redirected environment.")
    if not folder.exists():
        venv.EnvBuilder(with_pip=True).create(folder)
    if not (folder / "pyvenv.cfg").is_file():
        raise ValueError("Incomplete virtual environment.")
    subprocess.run([str(python), "-I", "-m", "pip", "--disable-pip-version-check",
                    "install", "--only-binary=:all:", "--require-hashes", "-r",
                    str(Path(__file__).with_name("requirements.txt"))], check=True)
