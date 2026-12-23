"""PresentMon subprocess wrapper — live FPS from frame-time data."""

import csv
import os
import subprocess
import threading
import time
from collections import deque

from core import config, state
from core.log import log

CREATE_NO_WINDOW = 0x08000000
_pm_proc = {"proc": None}
_stop_event = threading.Event()


def _col_index(header, names):
    low = [h.strip().strip('"').lower() for h in header]
    for n in names:
        n = n.lower()
        if n in low:
            return low.index(n)
    return None


def _read_stream(stdout):
    reader = csv.reader(stdout)
    header = None
    ms_col = None
    app_col = None
    samples = deque(maxlen=30)
    last_update = 0.0
    seen_apps = set()

    for row in reader:
        if _stop_event.is_set():
            return
        if header is None:
            if not row:
                continue
            first = row[0].strip().strip('"')
            if first.lower() == "application":
                header = [c.strip().strip('"') for c in row]
                ms_col = _col_index(header,
                    ["msBetweenPresents", "MsBetweenPresents", "FrameTime"])
                app_col = _col_index(header, ["Application"])
                if ms_col is None:
                    log(f"[fps] no frame-time column: {header[:12]}")
                    return
            continue
        if ms_col is None or len(row) <= ms_col:
            continue
        try:
            ms = float(row[ms_col])
        except (ValueError, IndexError):
            continue
        if ms <= 0:
            continue
        fps = 1000.0 / ms
        if fps < 1 or fps > 1000:
            continue
        if app_col is not None and len(row) > app_col:
            app = row[app_col].strip().strip('"')
            if app.lower() in config.SKIP_APPS or "presentmon" in app.lower():
                continue
            if app and app not in seen_apps and len(seen_apps) < 5:
                seen_apps.add(app)
                log(f"[fps] PresentMon capturing: {app}")
        samples.append(fps)
        now = time.time()
        if now - last_update >= 0.25 and samples:
            avg = int(round(sum(samples) / len(samples)))
            with state.lock:
                state.metrics["fps"] = avg
            last_update = now


def _loop():
    pm = config.resource_path("PresentMon.exe")
    if not os.path.exists(pm):
        log(f"[fps] PresentMon.exe not found at {pm}")
        return
    while not _stop_event.is_set():
        try:
            proc = subprocess.Popen(
                [pm, "--output_stdout", "--stop_existing_session", "--v1_metrics"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="ignore", bufsize=1,
                creationflags=CREATE_NO_WINDOW,
            )
            _pm_proc["proc"] = proc
            _read_stream(proc.stdout)
        except Exception as e:
            log(f"[fps] PresentMon error: {e}")
        if _stop_event.is_set():
            break
        time.sleep(2)


def start():
    _stop_event.clear()
    t = threading.Thread(target=_loop, daemon=True, name="fps-collector")
    t.start()
    log("[fps] started")
    return t


def stop():
    _stop_event.set()
    cleanup()


def cleanup():
    p = _pm_proc.get("proc")
    if p:
        try:
            p.terminate()
            p.wait(timeout=2)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass
        _pm_proc["proc"] = None
    try:
        subprocess.run(["taskkill", "/F", "/IM", "PresentMon.exe"],
                       capture_output=True, timeout=3)
    except Exception:
        pass
