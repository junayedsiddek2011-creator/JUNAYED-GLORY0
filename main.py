# ═══════════════════════════════════════════════════════════════
# main.py — BRYAN CODEX  |  TCP BOT  (MULTI SERVER)
# © 2025 BRYAN CODEX — Made by BRYAN CODER — DON'T CHANGE CREDIT
# Entry point: python main.py
# ═══════════════════════════════════════════════════════════════

# ───────────────────────────────────────────────────────────────
# AUTO-INSTALL: host requirements.txt install na korle nije install kore
# ───────────────────────────────────────────────────────────────
import importlib.util
import os
import subprocess
import sys


def _missing_modules():
    need = ["cfonts", "httpx", "aiohttp", "Crypto", "jwt", "requests", "pytz",
            "psutil", "google.protobuf", "dotenv"]
    out = []
    for m in need:
        try:
            if importlib.util.find_spec(m) is None:
                out.append(m)
        except (ImportError, ValueError):
            out.append(m)
    return out


def _ensure_requirements():
    missing = _missing_modules()
    if not missing:
        return
    if os.environ.get("_BOT_PIP_DONE") == "1":
        print("[setup] still missing after install:", ", ".join(missing))
        return
    print("[setup] missing libraries:", ", ".join(missing), "-> installing (1-3 min) ...", flush=True)
    req = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
    base = [sys.executable, "-m", "pip", "install", "--no-input", "-r", req]
    for extra in ([], ["--user"], ["--break-system-packages"]):
        if subprocess.call(base + extra) == 0:
            print("[setup] install OK -> restarting ...", flush=True)
            os.environ["_BOT_PIP_DONE"] = "1"
            os.execv(sys.executable, [sys.executable] + sys.argv)
    print("[setup] pip install FAILED. Open Terminal and run: python -m pip install -r requirements.txt", flush=True)
    sys.exit(1)


_ensure_requirements()

import asyncio
import time
import os
from cfonts import render

import credits
credits.enforce()          # credit lock: BRYAN CODER
import sessions as sessions_mod


def log(level, message):
    icons = {
        "INFO":  ("\033[1;36m", "ℹ"),
        "OK":    ("\033[1;32m", "✔"),
        "WAIT":  ("\033[1;33m", "⏳"),
        "WARN":  ("\033[1;33m", "⚠"),
        "ERROR": ("\033[1;31m", "✘"),
        "BOT":   ("\033[1;35m", "★"),
    }
    color, icon = icons.get(level, ("\033[1;37m", "•"))
    reset = "\033[0m"
    ts = time.strftime("%H:%M:%S")
    print(f"\033[1;90m[{ts}]{reset} {color}{icon} {level:<5}{reset} │ {message}")


def print_banner():
    """BRYAN CODEX banner + short info"""
    os.system("clear")
    print()
    print(render("BRYAN", colors=["red", "white"], align="center"))
    print(render("CODEX", colors=["cyan", "white"], align="center"))
    print()
    print(f"\033[1;35m{'═' * 60}\033[0m")
    print(f"\033[1;33m{'BRYAN CODEX TCP  •  PREMIUM'.center(60)}\033[0m")
    print(f"\033[1;35m{'═' * 60}\033[0m")
    print(f"\033[1;37m{'EVO  •  TEAM  •  MATCH  •  ONLINE'.center(60)}\033[0m")
    print(f"\033[1;35m{'═' * 60}\033[0m")
    print(f"\033[1;36m{'© BRYAN CODEX PREMIUM'.center(60)}\033[0m")
    print(f"\033[1;35m{'═' * 60}\033[0m")
    for _l in credits.banner_lines():
        print(f"\033[1;32m{_l.center(60)}\033[0m")
    print(f"\033[1;35m{'═' * 60}\033[0m")
    print()


async def run_all():
    print_banner()
    sessions = sessions_mod.load_sessions()
    log("INFO", "Servers loaded : " + ", ".join(sessions.keys()))
    log("INFO", f"Default server : {sessions_mod.DEFAULT_REGION}")
    print()
    await asyncio.gather(*[s_.run_forever() for s_ in sessions.values()])


if __name__ == '__main__':
    try:
        asyncio.run(run_all())
    except KeyboardInterrupt:
        print("\n\033[1;31m▌ BRYAN CODEX — BOT STOPPED ▌\033[0m\n")
