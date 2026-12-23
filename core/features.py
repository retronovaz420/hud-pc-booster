"""Extra features: sysinfo, benchmark, suspend, game detection, log, settings."""

import json
import os
import platform
import subprocess
import threading
import time

import psutil

from core import config
from core.log import log

CREATE_NO_WINDOW = 0x08000000


# ==================================================================
#  SYSTEM INFO  (cached after first call)
# ==================================================================
_sysinfo_cache = None
_sysinfo_lock = threading.Lock()


def get_sysinfo() -> dict:
    global _sysinfo_cache
    with _sysinfo_lock:
        if _sysinfo_cache is not None:
            return _sysinfo_cache

    def _ps(cmd):
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command", cmd],
                capture_output=True, text=True, timeout=10,
                creationflags=CREATE_NO_WINDOW,
            )
            return (r.stdout or "").strip()
        except Exception:
            return ""

    cpu = _ps("(Get-CimInstance Win32_Processor | Select-Object -First 1).Name")
    gpu = _ps(
        "(Get-CimInstance Win32_VideoController | "
        "Where-Object {$_.AdapterRAM -gt 0} | "
        "Select-Object -First 1).Name"
    )
    if not gpu:
        gpu = _ps("(Get-CimInstance Win32_VideoController | Select-Object -First 1).Name")

    result = {
        "cpu": cpu or "Unknown",
        "gpu": gpu or "Unknown",
        "ram_gb": round(psutil.virtual_memory().total / 1024 ** 3, 1),
        "windows": platform.platform(),
        "hostname": platform.node(),
    }
    with _sysinfo_lock:
        _sysinfo_cache = result
    return result


# ==================================================================
#  BENCHMARK  (integer math — pure CPU stress, no GPU)
# ==================================================================
def run_benchmark(duration: int = 5) -> dict:
    """Simple integer-math CPU benchmark. Returns score + ops/sec."""
    start = time.time()
    counter = 0
    x = 1.0001
    while time.time() - start < duration:
        for _ in range(10000):
            x = (x * 1.0000001) % 1000000
            counter += 1
    elapsed = max(0.1, time.time() - start)
    ops_per_sec = counter / elapsed
    score = int(ops_per_sec / 1000)
    log(f"[benchmark] score={score} ops/s={int(ops_per_sec)} dur={elapsed:.2f}s")
    return {
        "score": score,
        "ops_per_sec": int(ops_per_sec),
        "duration": round(elapsed, 2),
    }


# ==================================================================
#  PROCESS SUSPEND / RESUME
# ==================================================================
def suspend_process(pid: int):
    try:
        p = psutil.Process(int(pid))
        name = p.name()
        p.suspend()
        return True, name
    except psutil.NoSuchProcess:
        return False, "not found"
    except psutil.AccessDenied:
        return False, "need admin"
    except Exception as e:
        return False, str(e)


def resume_process(pid: int):
    try:
        p = psutil.Process(int(pid))
        name = p.name()
        p.resume()
        return True, name
    except psutil.NoSuchProcess:
        return False, "not found"
    except psutil.AccessDenied:
        return False, "need admin"
    except Exception as e:
        return False, str(e)


# ==================================================================
#  GAME DETECTION
# ==================================================================
GAME_PROCESSES = {
    "cs2.exe", "csgo.exe", "valorant.exe", "valorant-win64-shipping.exe",
    "fortniteclient-win64-shipping.exe", "gta5.exe", "gtav.exe",
    "r5apex.exe", "apex_legends.exe", "warzone.exe", "modernwarfare.exe",
    "cod.exe", "dota2.exe", "overwatch.exe", "rocketleague.exe",
    "r6.exe", "rainbowsix.exe", "minecraft.exe", "javaw.exe",
    "pubg.exe", "tslgame.exe", "eldenring.exe", "cyberpunk2077.exe",
    "witcher3.exe", "destiny2.exe", "dbd.exe", "phasmophobia.exe",
    "amongus.exe", "fall guys.exe", "robloxplayerbeta.exe",
    "robloxplayer.exe", "league of legends.exe", "lol.exe",
}


def detect_game():
    """Return name of the first running game, or None."""
    try:
        for p in psutil.process_iter(['name']):
            name = (p.info.get('name') or '').lower()
            if name in GAME_PROCESSES:
                return name
    except Exception:
        pass
    return None


# ==================================================================
#  LOG VIEWER
# ==================================================================
def get_log(lines: int = 150):
    try:
        with open(config.LOG_FILE, encoding='utf-8') as f:
            content = f.readlines()
        return [l.rstrip('\n') for l in content[-lines:]]
    except Exception:
        return []


# ==================================================================
#  SETTINGS (persistent JSON)
# ==================================================================
SETTINGS_FILE = os.path.join(config.APP_DIR, "settings.json")


def load_settings() -> dict:
    defaults = {
        "temp_alert_cpu": 85,
        "temp_alert_gpu": 85,
        "auto_boost": False,
        "theme": "cyber",
        "overlay_x": 20,
        "overlay_y": 20,
        "overlay_opacity": 0.88,
    }
    try:
        with open(SETTINGS_FILE, encoding='utf-8') as f:
            loaded = json.load(f)
        defaults.update(loaded)
        return defaults
    except Exception:
        return defaults


def save_settings(s: dict) -> None:
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(s, f, indent=2)
    except Exception as e:
        log(f"[settings] save err: {e}")
