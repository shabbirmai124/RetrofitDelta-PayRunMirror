"""Set up the local Python environment and build the verification engine."""

from pathlib import Path
import os, sys, subprocess, shutil, venv

root = Path(__file__).resolve().parent
os.chdir(root)
if sys.version_info < (3, 11):
    raise SystemExit("Use Python 3.11 or 3.12.")
if not shutil.which("cargo"):
    raise SystemExit(
        "Install stable Rust and its build tools, then reopen your terminal."
    )
env = root / ".venv"
python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if not python.exists():
    venv.create(env, with_pip=True)


def run(*args):
    subprocess.run(args, check=True)


marker = env / "installed.txt"
spec = Path("requirements.txt").read_text()
if not marker.exists() or marker.read_text() != spec:
    run(python, "-m", "pip", "install", "-r", "requirements.txt")
    marker.write_text(spec)
run("cargo", "build", "--locked", "--release")
if "--test" in sys.argv:
    run("cargo", "test", "--locked")
    run(python, "-m", "unittest", "discover", "-s", "tests", "-v")
else:
    run(python, "server.py")
