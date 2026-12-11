# ═══════════════════════════════════════════════════════════════
# credits.py — BRYAN CODER credit lock
# THIS WAS MADE BY BRYAN CODER — DON'T CHANGE CREDIT
# ═══════════════════════════════════════════════════════════════
import hashlib
import os
import sys

CREDIT_TEXT = "THIS WAS MADE BY BRYAN CODER — DON'T CHANGE CREDIT"
CREDIT_NAME = "BRYAN CODER"
# SHA-256 of CREDIT_TEXT. If the text above is edited, this check fails and the bot refuses to start.
_CREDIT_SHA256 = "0e5baf973765ecb3b0b66868dbf7219b33a7c80a4e4b8535d66625ffa9ce8b6f"

# files that must keep the creator's name in them
_GUARDED_FILES = ("main.py", "bot_core.py")


def _fail(reason):
    print("\n\033[1;31m" + "═" * 62)
    print("  ✘ CREDIT PROTECTION: " + reason)
    print("  " + CREDIT_TEXT)
    print("  Restore the original credit to run this bot.")
    print("═" * 62 + "\033[0m\n")
    sys.exit(1)


def enforce():
    """Called from main.py at start-up."""
    if hashlib.sha256(CREDIT_TEXT.encode("utf-8")).hexdigest() != _CREDIT_SHA256:
        _fail("credit text was modified")
    base = os.path.dirname(os.path.abspath(__file__))
    for name in _GUARDED_FILES:
        path = os.path.join(base, name)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                if CREDIT_NAME not in f.read():
                    _fail(f"creator name missing in {name}")
        except FileNotFoundError:
            _fail(f"{name} is missing")


def banner_lines():
    return [CREDIT_TEXT, "© BRYAN CODER — ALL RIGHTS RESERVED"]
