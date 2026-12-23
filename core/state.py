"""Shared runtime state: metrics, history, locks, toggles."""

import threading
from collections import deque
from core.config import HISTORY_LEN

# ------------------------------------------------------------------
#  Metrics — updated by collector thread, read by Flask routes / overlay
# ------------------------------------------------------------------
metrics = {
    "cpu": 0.0,
    "ram": 0.0,
    "gpu": 0.0,
    "vram": 0.0,
    "temp": 0.0,
    "ctemp": 0.0,
    "fps": 0,
    "overlay": True,
    "net_down": 0.0,
    "net_up": 0.0,
    "disk_r": 0.0,
    "disk_w": 0.0,
    "battery": -1,
    "battery_time": 0,
    "uptime": 0,
    "health": 100,
    "fan": -1,
    "fan_pct": -1,
    "gpu_clock": 0.0,
    "gpu_power": 0.0,
}

lock = threading.Lock()

# ------------------------------------------------------------------
#  Overlay visibility and scale
# ------------------------------------------------------------------
_overlay_visible = True
_SCALES = {"small": 0.8, "medium": 1.0, "large": 1.25}
_current_scale = 1.0

# ------------------------------------------------------------------
#  History buffers (sparkline graphs)
# ------------------------------------------------------------------
_history = {
    "cpu": deque(maxlen=HISTORY_LEN),
    "gpu": deque(maxlen=HISTORY_LEN),
    "ram": deque(maxlen=HISTORY_LEN),
    "fps": deque(maxlen=HISTORY_LEN),
}
_history_lock = threading.Lock()

# ------------------------------------------------------------------
#  Tweak state cache
# ------------------------------------------------------------------
tweak_cache = {"states": {}, "ts": 0.0}
tweak_refreshing = {"flag": False}
tweak_lock = threading.Lock()

# ------------------------------------------------------------------
#  PresentMon child process handle
# ------------------------------------------------------------------
pm_proc = {"proc": None}

# ------------------------------------------------------------------
#  Helpers — use these instead of poking globals directly
# ------------------------------------------------------------------
def snapshot_metrics() -> dict:
    """Return a copy of the current metrics dict (thread-safe)."""
    with lock:
        return dict(metrics)


def push_history(cpu: float, gpu: float, ram: float, fps: int) -> None:
    """Append one sample to each history buffer."""
    with _history_lock:
        _history["cpu"].append(round(cpu, 1))
        _history["gpu"].append(round(gpu, 1))
        _history["ram"].append(round(ram, 1))
        _history["fps"].append(int(fps))


def get_history() -> dict:
    """Return a copy of all history buffers (thread-safe)."""
    with _history_lock:
        return {k: list(v) for k, v in _history.items()}


def is_overlay_visible() -> bool:
    return _overlay_visible


def set_overlay_visible(show: bool) -> None:
    """Set overlay visibility flag and mirror into metrics."""
    global _overlay_visible
    _overlay_visible = bool(show)
    with lock:
        metrics["overlay"] = _overlay_visible


def get_scale() -> float:
    return _current_scale


def set_scale(name: str) -> bool:
    """Change overlay scale by name ('small'/'medium'/'large')."""
    global _current_scale
    if name in _SCALES:
        with lock:
            _current_scale = _SCALES[name]
        return True
    return False
