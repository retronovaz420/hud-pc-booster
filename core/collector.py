"""Background metric collector — the 1Hz sensor loop.

Reads CPU/RAM via psutil, GPU via core.sensors, and computes
network/disk rates from counter deltas. Pushes everything into
core.state.metrics and core.state._history.
"""

import threading
import time

import psutil

from core import state
from core.log import log
from core.sensors import read_gpu_all, read_cpu_temp


_stop_event = threading.Event()


def _baseline():
    """Capture initial net/disk counters for delta calculation."""
    try:
        net = psutil.net_io_counters()
        net_base = {"down": net.bytes_recv, "up": net.bytes_sent, "t": time.time()}
    except Exception:
        net_base = {"down": 0, "up": 0, "t": time.time()}
    try:
        disk = psutil.disk_io_counters()
        if disk:
            disk_base = {"r": disk.read_bytes, "w": disk.write_bytes, "t": time.time()}
        else:
            disk_base = {"r": 0, "w": 0, "t": time.time()}
    except Exception:
        disk_base = {"r": 0, "w": 0, "t": time.time()}
    return net_base, disk_base


def _read_net(net_base):
    """Return (down_kbps, up_kbps). Updates net_base in place."""
    try:
        now = time.time()
        net = psutil.net_io_counters()
        dt = max(0.5, now - net_base["t"])
        down = max(0, (net.bytes_recv - net_base["down"]) / 1024 / dt)
        up = max(0, (net.bytes_sent - net_base["up"]) / 1024 / dt)
        net_base.update(down=net.bytes_recv, up=net.bytes_sent, t=now)
        return round(down, 1), round(up, 1)
    except Exception:
        return 0.0, 0.0


def _read_disk(disk_base):
    """Return (read_mbps, write_mbps). Updates disk_base in place."""
    try:
        disk = psutil.disk_io_counters()
        if not disk:
            return 0.0, 0.0
        now = time.time()
        dt = max(0.5, now - disk_base["t"])
        r = max(0, (disk.read_bytes - disk_base["r"]) / 1024 / 1024 / dt)
        w = max(0, (disk.write_bytes - disk_base["w"]) / 1024 / 1024 / dt)
        disk_base.update(r=disk.read_bytes, w=disk.write_bytes, t=now)
        return round(r, 2), round(w, 2)
    except Exception:
        return 0.0, 0.0


def _read_battery():
    """Return (percent, seconds_left). (-1, 0) if no battery (desktop)."""
    try:
        bat = psutil.sensors_battery()
        if not bat:
            return -1, 0
        pct = int(round(bat.percent))
        if bat.power_plugged:
            return pct, 0
        if bat.secsleft in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN):
            return pct, 0
        return pct, int(bat.secsleft)
    except Exception:
        return -1, 0


def _read_uptime():
    try:
        return int(time.time() - psutil.boot_time())
    except Exception:
        return 0


def _compute_health(cpu, ram, ctemp, gtemp, gpu):
    """Composite health score 0-100 (100 = fully healthy)."""
    health = 100
    if cpu > 80:
        health -= 15
    if ram > 85:
        health -= 20
    if ctemp > 80:
        health -= 25
    if gtemp > 85:
        health -= 25
    if gpu > 95:
        health -= 10
    return max(0, health)


def _loop():
    """Main collector loop — daemon thread, runs until process exits."""
    # Prime psutil's CPU counter so the first real reading isn't 0
    psutil.cpu_percent(interval=None)
    time.sleep(0.5)

    net_base, disk_base = _baseline()

    while not _stop_event.is_set():
        try:
            cpu = psutil.cpu_percent(interval=1)   # blocks 1s — proper sample
            ram = psutil.virtual_memory().percent
            g = read_gpu_all()
            ctemp = read_cpu_temp()
            net_d, net_u = _read_net(net_base)
            disk_r, disk_w = _read_disk(disk_base)
            battery, battery_time = _read_battery()
            uptime = _read_uptime()
            health = _compute_health(cpu, ram, ctemp, g["temp"], g["usage"])

            with state.lock:
                state.metrics.update(
                    cpu=cpu, ram=ram,
                    gpu=g["usage"], vram=g["vram"], temp=g["temp"],
                    ctemp=ctemp, fan=g["fan"], fan_pct=g["fan_pct"],
                    gpu_clock=g["clock"], gpu_power=g["power"],
                    net_down=net_d, net_up=net_u,
                    disk_r=disk_r, disk_w=disk_w,
                    battery=battery, battery_time=battery_time,
                    uptime=uptime, health=health,
                )
                cur_fps = state.metrics["fps"]

            state.push_history(cpu, g["usage"], ram, cur_fps)

        except Exception as e:
            log(f"[collector] err: {e}")

        # Small pause so the loop doesn't hammer — actual pace is ~1.2s
        time.sleep(0.2)


def start():
    """Start the collector thread (daemon). Idempotent-safe."""
    _stop_event.clear()
    t = threading.Thread(target=_loop, daemon=True, name="collector")
    t.start()
    log("[collector] started")
    return t


def stop():
    """Request the collector to stop after the current iteration."""
    _stop_event.set()
