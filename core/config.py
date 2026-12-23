"""Configuration: paths, constants, and resource resolution."""

import os
import sys
from pathlib import Path

# ---------------------------------------------------------
#  App identity
# ---------------------------------------------------------
APP_NAME = "HUD"
APP_VERSION = "0.1.0"

# ---------------------------------------------------------
#  API / server
# ---------------------------------------------------------
API_TOKEN = "Home-Pc"
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 5000

# ---------------------------------------------------------
#  Directories
# ---------------------------------------------------------
def _app_data_dir() -> str:
    """Per-user app data directory (%APPDATA%\\HUD)."""
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / APP_NAME
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return str(Path(__file__).resolve().parent.parent)
    return str(path)

APP_DIR = _app_data_dir()

# ---------------------------------------------------------
#  State files  (paths inside APP_DIR)
# ---------------------------------------------------------
STICKY_FILE = os.path.join(APP_DIR, "sticky_tweaks.json")
STICKY_PS   = os.path.join(APP_DIR, "hud_sticky.ps1")
STICKY_TASK = "HUD-Sticky"
BOOST_FILE  = os.path.join(APP_DIR, "boost_mode.json")
LOG_FILE    = os.path.join(APP_DIR, "hud.log")

# ---------------------------------------------------------
#  Restore point
# ---------------------------------------------------------
AUTO_RESTORE = True
RESTORE_COOLDOWN = 1800     # seconds between auto restore points

# ---------------------------------------------------------
#  Caching
# ---------------------------------------------------------
TWEAK_CACHE_TTL = 300       # seconds before tweak state cache is stale

# ---------------------------------------------------------
#  Metrics / history
# ---------------------------------------------------------
HISTORY_LEN = 60            # sparkline window size (samples)

# ---------------------------------------------------------
#  Resource resolution (dev vs PyInstaller onefile)
# ---------------------------------------------------------
def resource_path(name: str) -> str:
    """Resolve a bundled resource path (e.g. PresentMon.exe).

    - In dev:  <repo root>/<name>
    - In exe:  <sys._MEIPASS>/<name>
    """
    if hasattr(sys, "_MEIPASS"):
        return str(Path(sys._MEIPASS) / name)
    return str(Path(__file__).resolve().parent.parent / name)
