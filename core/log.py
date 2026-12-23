"""Log file redirect — gives the exe a diagnostic log."""

import sys
import time
from core.config import LOG_FILE

_redirected = False


def setup_logging() -> None:
    """Redirect stdout/stderr to the log file. Idempotent."""
    global _redirected
    if _redirected:
        return
    try:
        f = open(LOG_FILE, "a", buffering=1, encoding="utf-8")
        f.write(f"\n=== HUD start {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
        f.flush()
        sys.stdout = f
        sys.stderr = f
        _redirected = True
    except OSError as e:
        print(f"[log] could not open {LOG_FILE}: {e}")


def log(msg: str) -> None:
    """Write a message to current stdout (log file after setup_logging)."""
    try:
        print(msg)
    except Exception:
        pass
