"""Configuration: paths, constants, and resource resolution."""

import os
import sys
from pathlib import Path

APP_NAME = "HUD"
APP_VERSION = "0.1.0"

# API / server
API_TOKEN = "Home-Pc"
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 5000

# Apps PresentMon reports but are not games
SKIP_APPS = {
    "dwm.exe", "explorer.exe", "searchhost.exe",
    "shellexperiencehost.exe", "startmenuexperiencehost.exe",
    "textinputhost.exe", "applicationframehost.exe",
    "systemsettings.exe", "lockapp.exe",
}

# Directories
def _app_data_dir() -> str:
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / APP_NAME
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return str(Path(__file__).resolve().parent.parent)
    return str(path)

APP_DIR = _app_data_dir()

# State files
STICKY_FILE = os.path.join(APP_DIR, "sticky_tweaks.json")
STICKY_PS   = os.path.join(APP_DIR, "hud_sticky.ps1")
STICKY_TASK = "HUD-Sticky"
BOOST_FILE  = os.path.join(APP_DIR, "boost_mode.json")
LOG_FILE    = os.path.join(APP_DIR, "hud.log")

# Restore point
AUTO_RESTORE = True
RESTORE_COOLDOWN = 1800

# Caching
TWEAK_CACHE_TTL = 300

# Metrics / history
HISTORY_LEN = 60

# Resource resolution (dev vs PyInstaller onefile)
def resource_path(name: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        return str(Path(sys._MEIPASS) / name)
    return str(Path(__file__).resolve().parent.parent / name)
