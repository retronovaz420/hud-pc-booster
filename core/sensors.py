"""Hardware sensor reading — GPU, CPU temp, fan, VRAM, clock, power.

Uses PyLibreHardwareMonitor (LibreHardwareMonitor wrapper).

AMD notes:
  - Load: prefer "D3D 3D" (real 3D engine activity), fall back to "GPU Core"
    (the "GPU Core" load sensor on AMD is often 0.0 — a known driver quirk)
  - VRAM: read "SmallData" category (Windows exposes it as GPU Memory Used)
  - Temp: match "core" but skip "vrm" / "hot" (those are sub-sensors)
"""

import threading

from core.log import log

# ------------------------------------------------------------------
#  Hardware monitor init  (once per process)
# ------------------------------------------------------------------
computer = None
HAS_GPU = False
_init_lock = threading.Lock()


def _init():
    """Initialize LibreHardwareMonitor once. Safe to call repeatedly."""
    global computer, HAS_GPU
    with _init_lock:
        if computer is not None:
            return
        try:
            from PyLibreHardwareMonitor import Computer
            computer = Computer()
            HAS_GPU = True
            log("[sensors] LHM initialized")
        except Exception as e:
            log(f"[sensors] LHM init failed: {e}")
            HAS_GPU = False


# ------------------------------------------------------------------
#  GPU — all metrics in one pass
# ------------------------------------------------------------------
def read_gpu_all() -> dict:
    """Read all GPU metrics in one pass.

    Returns a dict with keys:
      usage    - GPU usage % (0-100)
      vram     - VRAM used in MB
      temp     - GPU temperature in C
      fan      - fan RPM (-1 if unavailable)
      fan_pct  - fan % (-1 if unavailable)
      clock    - GPU core clock in MHz (0 if unavailable)
      power    - GPU package power in W (0 if unavailable)
    """
    result = {
        "usage": 0.0,
        "vram": 0.0,
        "temp": 0.0,
        "fan": -1,
        "fan_pct": -1,
        "clock": 0.0,
        "power": 0.0,
    }
    if not HAS_GPU or computer is None:
        return result
    try:
        for gn, sensors in computer.gpu.items():
            if not isinstance(sensors, dict):
                continue

            # ---- Load: D3D 3D preferred (real AMD usage), GPU Core fallback ----
            loads = sensors.get("Load", {})
            if isinstance(loads, dict):
                d3d_3d = 0.0
                gpu_core = 0.0
                for k, v in loads.items():
                    if v is None:
                        continue
                    lk = str(k).lower()
                    try:
                        fv = float(v)
                    except (TypeError, ValueError):
                        continue
                    if ("d3d" in lk and "3d" in lk
                            and "priority" not in lk
                            and "compute" not in lk
                            and "copy" not in lk
                            and "video" not in lk
                            and "audio" not in lk
                            and "timer" not in lk
                            and "security" not in lk):
                        d3d_3d = max(d3d_3d, fv)
                    elif "gpu core" in lk:
                        gpu_core = max(gpu_core, fv)
                result["usage"] = d3d_3d if d3d_3d > 0 else gpu_core

            # ---- Temperature: GPU Core (skip VRM / hotspot) ----
            temps = sensors.get("Temperature", {})
            if isinstance(temps, dict):
                for k, v in temps.items():
                    if v is None:
                        continue
                    lk = str(k).lower()
                    if "core" in lk and "vrm" not in lk and "hot" not in lk:
                        try:
                            result["temp"] = max(result["temp"], float(v))
                        except (TypeError, ValueError):
                            pass

            # ---- VRAM: SmallData + Data, used only (skip shared) ----
            for cat in ("SmallData", "Data"):
                sd = sensors.get(cat, {})
                if isinstance(sd, dict):
                    for k, v in sd.items():
                        if v is None:
                            continue
                        lk = str(k).lower()
                        if ("memory" in lk
                                and "used" in lk
                                and "shared" not in lk):
                            try:
                                result["vram"] = max(result["vram"], float(v))
                            except (TypeError, ValueError):
                                pass

            # ---- Fan RPM ----
            fans = sensors.get("Fan", {})
            if isinstance(fans, dict):
                for k, v in fans.items():
                    if v is None:
                        continue
                    try:
                        fv = float(v)
                        if fv > 0:
                            result["fan"] = max(result["fan"], int(fv))
                    except (TypeError, ValueError):
                        pass

            # ---- Fan % (Control category) ----
            ctrls = sensors.get("Control", {})
            if isinstance(ctrls, dict):
                for k, v in ctrls.items():
                    if v is None:
                        continue
                    if "fan" in str(k).lower():
                        try:
                            result["fan_pct"] = max(result["fan_pct"], int(float(v)))
                        except (TypeError, ValueError):
                            pass

            # ---- GPU Core clock ----
            clocks = sensors.get("Clock", {})
            if isinstance(clocks, dict):
                for k, v in clocks.items():
                    if v is None:
                        continue
                    if "gpu core" in str(k).lower():
                        try:
                            result["clock"] = max(result["clock"], float(v))
                        except (TypeError, ValueError):
                            pass

            # ---- GPU power ----
            powers = sensors.get("Power", {})
            if isinstance(powers, dict):
                for k, v in powers.items():
                    if v is None:
                        continue
                    lk = str(k).lower()
                    if "package" in lk or ("gpu" in lk and "power" in lk):
                        try:
                            result["power"] = max(result["power"], float(v))
                        except (TypeError, ValueError):
                            pass
    except Exception as e:
        log(f"[sensors] read_gpu_all err: {e}")
    return result


# ------------------------------------------------------------------
#  CPU temperature
# ------------------------------------------------------------------
def read_cpu_temp() -> float:
    """Read CPU package temperature in C. Returns 0.0 if unavailable."""
    if not HAS_GPU or computer is None:
        return 0.0
    try:
        fallback = None
        for cn, sensors in computer.cpu.items():
            if not isinstance(sensors, dict):
                continue
            for sn, val in sensors.get("Temperature", {}).items():
                if val is None:
                    continue
                ln = str(sn).lower()
                # AMD: "Tctl/Tdie" or "CPU Package"; Intel: "CPU Package"
                if "package" in ln or "tctl" in ln or "tdie" in ln:
                    try:
                        return float(val)
                    except (TypeError, ValueError):
                        continue
                if fallback is None:
                    try:
                        fallback = float(val)
                    except (TypeError, ValueError):
                        pass
        if fallback is not None:
            return fallback
    except Exception as e:
        log(f"[sensors] read_cpu_temp err: {e}")
    return 0.0


# ------------------------------------------------------------------
#  Diagnostics — dump all sensors for debugging
# ------------------------------------------------------------------
def dump_gpu_sensors() -> list:
    """Return a list of (name, category, sensor, value) tuples for all GPU sensors.

    Useful for debugging when a card reports different sensor names.
    """
    out = []
    if not HAS_GPU or computer is None:
        return out
    try:
        for gn, sensors in computer.gpu.items():
            if not isinstance(sensors, dict):
                continue
            for cat, items in sensors.items():
                if not isinstance(items, dict):
                    continue
                for k, v in items.items():
                    out.append((gn, cat, k, v))
    except Exception as e:
        log(f"[sensors] dump_gpu_sensors err: {e}")
    return out


# Auto-init at import time
_init()
