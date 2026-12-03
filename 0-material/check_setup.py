"""Setup check for the course: checks Python, venv, packages, ports and (optionally) Docker.

Run from the course folder with the course venv active:
    python 0-material/check_setup.py

Before installing, `python3 0-material/check_setup.py --python` works too
(checks the Python version only).
"""
import importlib.metadata as md
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parent.parent / "requirements.txt"
PORTS = {5001: "Starter Flask", 8000: "Starter FastAPI"}
OK, WARN, FAIL = "  ✔", "  !", "  ✘"
problems = 0


def report(sign: str, text: str) -> None:
    global problems
    if sign == FAIL:
        problems += 1
    print(f"{sign} {text}")


def version_tuple(text: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", text.split("b")[0].split("rc")[0])[:3])


def check_python() -> None:
    v = sys.version_info
    text = f"Python {v.major}.{v.minor}.{v.micro}"
    if (v.major, v.minor) < (3, 11):
        report(FAIL, f"{text}: the course needs 3.11 or newer (3.13 recommended)")
    elif (v.major, v.minor) > (3, 14):
        report(WARN, f"{text}: newer than tested (3.11–3.14), may work")
    else:
        report(OK, text)


def check_venv() -> None:
    if sys.prefix == sys.base_prefix:
        report(FAIL, "no venv active: in the course folder run `source .venv/bin/activate`"
                     " (Windows: `.venv\\Scripts\\activate`)")
    else:
        report(OK, f"venv active: {sys.prefix}")


def check_packages() -> None:
    if not REQUIREMENTS.exists():
        report(FAIL, f"{REQUIREMENTS} missing: run the script from the course folder")
        return
    missing, old = [], []
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        m = re.match(r"([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*(?:>=\s*([^,;\s]+))?", line)
        if not m:
            continue
        name, minimum = m.group(1), m.group(3)
        try:
            installed = md.version(name)
        except md.PackageNotFoundError:
            missing.append(name)
            continue
        if minimum and version_tuple(installed) < version_tuple(minimum):
            old.append(f"{name} {installed} (min. {minimum})")
    if missing:
        report(FAIL, f"missing packages: {', '.join(missing)} → `pip install -r requirements.txt`")
    if old:
        report(FAIL, f"outdated packages: {', '.join(old)} → `pip install -r requirements.txt`")
    if not missing and not old:
        report(OK, "all packages from requirements.txt installed"
                   f" (fastapi {md.version('fastapi')}, flask {md.version('flask')})")


def check_ports() -> None:
    for port, what in PORTS.items():
        with socket.socket() as s:
            busy = s.connect_ex(("127.0.0.1", port)) == 0
        if busy:
            report(WARN, f"Port {port} ({what}) is in use: is a server or container still running?")
        else:
            report(OK, f"Port {port} free ({what})")


def check_tool(cmd: str, args: list[str], needed_from: str) -> None:
    if shutil.which(cmd) is None:
        report(WARN, f"{cmd} not found (needed from {needed_from})")
        return
    try:
        out = subprocess.run([cmd, *args], capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        report(WARN, f"{cmd} does not respond (needed from {needed_from})")
        return
    first = (out.stdout or out.stderr).strip().splitlines()[:1]
    if out.returncode == 0:
        report(OK, first[0] if first else cmd)
    else:
        report(WARN, f"{cmd} installed but not ready (is the Docker daemon running?)"
                     f", needed from {needed_from}")


if __name__ == "__main__":
    print("Setup check Flask & FastAPI\n")
    check_python()
    if "--python" not in sys.argv:
        check_venv()
        check_packages()
        check_ports()
        check_tool("git", ["--version"], "chapter 8")
        check_tool("docker", ["info", "--format", "Docker {{.ServerVersion}}"], "chapter 7")
    print()
    if problems:
        print(f"{problems} problem(s). Details in 0-material/setup.md, section \"Problems\".")
        sys.exit(1)
    if "--python" in sys.argv:
        print("Python is fine. Next: venv and `pip install -r requirements.txt`.")
    else:
        print("All set. Warnings (!) are not critical for day 1.")
