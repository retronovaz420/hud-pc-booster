"""Flask API — HTTP routes for phone UI and overlay controls."""

import json
import os
import socket
import threading
import time

import psutil
from flask import Flask, jsonify, render_template, request

from core import config, state, sticky
from core.log import log
from core.ps_runner import _run_ps, ensure_restore_point
from core import features
from core.tweaks_data import (
    TWEAKS, BOOST_TWEAKS, applicable_tweaks, applicable_boost,
)
from core.scripts_data import SCRIPTS


app = Flask(__name__)


# ------------------------------------------------------------------
#  No-cache headers for all responses
# ------------------------------------------------------------------
@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp


def _tok_ok() -> bool:
    return request.headers.get("X-Token") == config.API_TOKEN


# ------------------------------------------------------------------
#  Boost state file helpers
# ------------------------------------------------------------------
def _load_boost() -> bool:
    try:
        with open(config.BOOST_FILE) as f:
            return bool(json.load(f).get("on", False))
    except Exception:
        return False


def _save_boost(on: bool) -> None:
    try:
        with open(config.BOOST_FILE, "w") as f:
            json.dump({"on": bool(on)}, f)
    except Exception as e:
        log(f"[boost] save err: {e}")


# ------------------------------------------------------------------
#  Tweak state cache (background refresh)
# ------------------------------------------------------------------
def _compute_tweak_states():
    applicable = applicable_tweaks()
    lines = ["$r = @{}"]
    for key, tw in applicable.items():
        lines.append(
            f"try {{ $r['{key}'] = [bool]({tw['check']}) }} catch {{ $r['{key}'] = $false }}"
        )
    lines.append("$r | ConvertTo-Json -Compress")
    out, err, rc = _run_ps("\n".join(lines), timeout=45)
    if rc == 0 and out:
        try:
            return json.loads(out.strip())
        except Exception as e:
            log(f"[tweaks] parse err: {e}")
    else:
        log(f"[tweaks] PS failed: {err[:200]}")
    return None


def _refresh_tweaks_bg():
    with state.tweak_lock:
        if state.tweak_refreshing["flag"]:
            return
        state.tweak_refreshing["flag"] = True
    def _work():
        try:
            states = _compute_tweak_states()
            if states is not None:
                with state.tweak_lock:
                    state.tweak_cache["states"] = states
                    state.tweak_cache["ts"] = time.time()
        finally:
            with state.tweak_lock:
                state.tweak_refreshing["flag"] = False
    threading.Thread(target=_work, daemon=True).start()


# ------------------------------------------------------------------
#  Health / metrics / history
# ------------------------------------------------------------------
@app.route("/api/health")
def api_health():
    return jsonify({"ok": True})


@app.route("/api/metrics")
def api_metrics():
    m = state.snapshot_metrics()
    m["boost_on"] = _load_boost()
    return jsonify(m)


@app.route("/api/history")
def api_history():
    return jsonify(state.get_history())


# ------------------------------------------------------------------
#  Overlay controls
# ------------------------------------------------------------------
@app.route("/api/resize")
def api_resize():
    size = request.args.get("size", "medium")
    ok = state.set_scale(size)
    return jsonify({"ok": ok})


@app.route("/api/overlay")
def api_overlay():
    show = request.args.get("show", "1") == "1"
    state.set_overlay_visible(show)
    try:
        from core import overlay
        overlay.set_visible(show)
    except (ImportError, Exception):
        pass
    return jsonify({"ok": True, "overlay": state.is_overlay_visible()})


# ------------------------------------------------------------------
#  Config
# ------------------------------------------------------------------
@app.route("/api/config")
def api_config_get():
    return jsonify({
        "auto_restore": config.AUTO_RESTORE,
    })


@app.route("/api/config/auto_restore", methods=["POST"])
def api_config_auto_restore():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    body = request.get_json(silent=True) or {}
    config.AUTO_RESTORE = bool(body.get("on", True))
    return jsonify({"ok": True, "auto_restore": config.AUTO_RESTORE})


# ------------------------------------------------------------------
#  Boost Mode
# ------------------------------------------------------------------
@app.route("/api/boost")
def api_boost_get():
    return jsonify({"on": _load_boost(), "tweaks": applicable_boost()})


@app.route("/api/boost/on", methods=["POST"])
def api_boost_on():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    ensured = ensure_restore_point()
    results = {}
    for key in applicable_boost():
        tw = TWEAKS.get(key)
        if not tw:
            continue
        try:
            out, err, rc = _run_ps(tw["apply"], timeout=90)
            results[key] = rc == 0
            if rc == 0:
                with state.tweak_lock:
                    state.tweak_cache["states"][key] = True
                    state.tweak_cache["ts"] = time.time()
        except Exception:
            results[key] = False
    try:
        _run_ps("powercfg -setactive SCHEME_MIN", timeout=15)
        results["power_plan"] = True
    except Exception:
        results["power_plan"] = False
    s = sticky.load()
    for key in applicable_boost():
        s.add(key)
    sticky.save(s)
    sticky.sync_task()
    _save_boost(True)
    return jsonify({"ok": True, "results": results, "restore": ensured})


@app.route("/api/boost/off", methods=["POST"])
def api_boost_off():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    results = {}
    for key in applicable_boost():
        tw = TWEAKS.get(key)
        if not tw:
            continue
        try:
            out, err, rc = _run_ps(tw["revert"], timeout=90)
            results[key] = rc == 0
            if rc == 0:
                with state.tweak_lock:
                    state.tweak_cache["states"][key] = False
                    state.tweak_cache["ts"] = time.time()
        except Exception:
            results[key] = False
    s = sticky.load()
    for key in applicable_boost():
        s.discard(key)
    sticky.save(s)
    sticky.sync_task()
    _save_boost(False)
    return jsonify({"ok": True, "results": results})


# ------------------------------------------------------------------
#  Tweaks — list / apply / revert / sticky
# ------------------------------------------------------------------
@app.route("/api/tweaks")
def api_tweaks_list():
    with state.tweak_lock:
        states = dict(state.tweak_cache["states"])
        age = time.time() - state.tweak_cache["ts"]
    if age > config.TWEAK_CACHE_TTL or not states:
        _refresh_tweaks_bg()
    stk = sticky.load()
    applicable = applicable_tweaks()
    result = {}
    for key, tw in applicable.items():
        result[key] = {
            "title": tw["title"],
            "desc": tw["desc"],
            "applied": bool(states.get(key, False)),
            "known": key in states,
            "sticky": key in stk,
        }
    return jsonify(result)


@app.route("/api/tweaks/refresh", methods=["POST"])
def api_tweaks_refresh():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    _refresh_tweaks_bg()
    return jsonify({"ok": True, "started": True})


@app.route("/api/tweaks/<key>/sticky", methods=["POST"])
def api_tweak_sticky(key):
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    if key not in TWEAKS:
        return jsonify({"ok": False, "error": "unknown"}), 404
    body = request.get_json(silent=True) or {}
    on = bool(body.get("on", True))
    updated = sticky.set_sticky(key, on)
    return jsonify({"ok": True, "sticky": updated})


@app.route("/api/tweaks/<key>/apply", methods=["POST"])
def api_tweak_apply(key):
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    applicable = applicable_tweaks()
    if key not in applicable:
        return jsonify({"ok": False, "error": "unknown"}), 404
    ensured = ensure_restore_point()
    out, err, rc = _run_ps(applicable[key]["apply"], timeout=90)
    if rc == 0:
        with state.tweak_lock:
            state.tweak_cache["states"][key] = True
            state.tweak_cache["ts"] = time.time()
        if key in sticky.load():
            sticky.sync_task()
    return jsonify({"ok": rc == 0, "output": out or err, "restore": ensured})


@app.route("/api/tweaks/<key>/revert", methods=["POST"])
def api_tweak_revert(key):
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    applicable = applicable_tweaks()
    if key not in applicable:
        return jsonify({"ok": False, "error": "unknown"}), 404
    out, err, rc = _run_ps(applicable[key]["revert"], timeout=90)
    if rc == 0:
        with state.tweak_lock:
            state.tweak_cache["states"][key] = False
            state.tweak_cache["ts"] = time.time()
    return jsonify({"ok": rc == 0, "output": out or err})


@app.route("/api/tweaks/revert-all", methods=["POST"])
def api_tweak_revert_all():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    applicable = applicable_tweaks()
    def _work():
        for key, tw in applicable.items():
            try:
                _run_ps(tw["revert"], timeout=20)
            except Exception:
                pass
        with state.tweak_lock:
            state.tweak_cache["states"] = {}
            state.tweak_cache["ts"] = 0
        _refresh_tweaks_bg()
    threading.Thread(target=_work, daemon=True).start()
    return jsonify({"ok": True, "started": True})


# ------------------------------------------------------------------
#  Scripts — list / run
# ------------------------------------------------------------------
@app.route("/api/scripts")
def api_scripts_list():
    return jsonify({
        k: {"title": v["title"], "desc": v["desc"]}
        for k, v in SCRIPTS.items()
    })


@app.route("/api/script/<name>", methods=["POST"])
def api_script_run(name):
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    if name not in SCRIPTS:
        return jsonify({"ok": False, "error": "unknown"}), 404
    ensured = False
    if name != "create_restore_point":
        ensured = ensure_restore_point()
    out, err, rc = _run_ps(SCRIPTS[name]["cmd"], timeout=600)
    return jsonify({"ok": rc == 0, "output": out or err, "restore": ensured})


# ------------------------------------------------------------------
#  Processes
# ------------------------------------------------------------------
@app.route("/api/processes")
def api_processes():
    procs = []
    for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
        try:
            i = p.info
            procs.append({
                "pid": i['pid'],
                "name": i['name'] or "?",
                "cpu": round(i['cpu_percent'] or 0, 1),
                "mem": round(i['memory_percent'] or 0, 1),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    procs.sort(key=lambda x: (x['cpu'] or 0) + (x['mem'] or 0), reverse=True)
    return jsonify({"processes": procs[:30]})


@app.route("/api/process/kill", methods=["POST"])
def api_process_kill():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    body = request.get_json(silent=True) or {}
    pid = body.get("pid")
    if not pid:
        return jsonify({"ok": False, "error": "no pid"}), 400
    try:
        p = psutil.Process(int(pid))
        name = p.name()
        p.terminate()
        try:
            p.wait(timeout=3)
        except psutil.TimeoutExpired:
            p.kill()
        return jsonify({"ok": True, "killed": name})
    except psutil.NoSuchProcess:
        return jsonify({"ok": False, "error": "not found"}), 404
    except psutil.AccessDenied:
        return jsonify({"ok": False, "error": "need admin"}), 403
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


# ------------------------------------------------------------------
#  Power
# ------------------------------------------------------------------
@app.route("/api/power", methods=["POST"])
def api_power():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    body = request.get_json(silent=True) or {}
    action = body.get("action")
    delay = int(body.get("delay", 30))
    if action not in ("shutdown", "restart", "sleep", "lock"):
        return jsonify({"ok": False, "error": "unknown action"}), 400
    try:
        if action == "shutdown":
            os.system(f"shutdown /s /t {delay}")
        elif action == "restart":
            os.system(f"shutdown /r /t {delay}")
        elif action == "sleep":
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        elif action == "lock":
            os.system("rundll32.exe user32.dll,LockWorkStation")
        return jsonify({"ok": True, "action": action, "delay": delay})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/power/cancel", methods=["POST"])
def api_power_cancel():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    os.system("shutdown /a")
    return jsonify({"ok": True})


# ------------------------------------------------------------------
#  Disk / network / startup
# ------------------------------------------------------------------
@app.route("/api/disk")
def api_disk():
    disks = []
    for part in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(part.mountpoint)
            disks.append({
                "mount": part.mountpoint,
                "total": round(u.total / 1024 ** 3, 1),
                "used": round(u.used / 1024 ** 3, 1),
                "free": round(u.free / 1024 ** 3, 1),
                "percent": round(u.percent, 1),
            })
        except (PermissionError, OSError):
            pass
    return jsonify({"disks": disks})


@app.route("/api/network")
def api_network():
    hostname = socket.gethostname()
    ips = []
    try:
        for iface, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET and not addr.address.startswith("127."):
                    ips.append({"iface": iface, "ip": addr.address})
    except Exception:
        pass
    return jsonify({"hostname": hostname, "ips": ips})


@app.route("/api/startup")
def api_startup():
    out, err, rc = _run_ps(
        "Get-CimInstance Win32_StartupCommand | "
        "Select-Object Name, Command, Location, User | "
        "ConvertTo-Json -Compress",
        timeout=15,
    )
    try:
        data = json.loads(out) if out else []
        if isinstance(data, dict):
            data = [data]
        return jsonify({"items": data})
    except Exception:
        return jsonify({"items": [], "error": err or "parse failed"})


# ------------------------------------------------------------------
#  Feature routes (sysinfo, benchmark, suspend, log, settings)
# ------------------------------------------------------------------
@app.route("/api/sysinfo")
def api_sysinfo():
    return jsonify(features.get_sysinfo())


@app.route("/api/benchmark", methods=["POST"])
def api_benchmark():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    result = features.run_benchmark(duration=5)
    return jsonify({"ok": True, **result})


@app.route("/api/process/suspend", methods=["POST"])
def api_suspend():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    body = request.get_json(silent=True) or {}
    pid = body.get("pid")
    if not pid:
        return jsonify({"ok": False, "error": "no pid"}), 400
    ok, info = features.suspend_process(pid)
    return jsonify({"ok": ok, "info": info})


@app.route("/api/process/resume", methods=["POST"])
def api_resume():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    body = request.get_json(silent=True) or {}
    pid = body.get("pid")
    if not pid:
        return jsonify({"ok": False, "error": "no pid"}), 400
    ok, info = features.resume_process(pid)
    return jsonify({"ok": ok, "info": info})


@app.route("/api/log")
def api_log():
    return jsonify({"lines": features.get_log(150)})


@app.route("/api/game_detected")
def api_game_detected():
    return jsonify({"game": features.detect_game()})


@app.route("/api/settings")
def api_settings_get():
    return jsonify(features.load_settings())


@app.route("/api/settings", methods=["POST"])
def api_settings_set():
    if not _tok_ok():
        return jsonify({"ok": False, "error": "bad token"}), 403
    body = request.get_json(silent=True) or {}
    features.save_settings(body)
    return jsonify({"ok": True})


# ------------------------------------------------------------------
#  HTML pages (templates created in Steps 12-13)
# ------------------------------------------------------------------
def _try_template(name):
    """Render template if it exists, else return None."""
    template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
    if not os.path.exists(os.path.join(template_dir, name)):
        return None
    try:
        return render_template(name)
    except Exception as e:
        log(f"[api] template {name} err: {e}")
        return None


@app.route("/")
def index():
    html = _try_template("index.html")
    if html is None:
        return (
            "<html><body style='background:#111;color:#e6f1ff;font-family:sans-serif;padding:2rem'>"
            "<h1>HUD API</h1><p>Dashboard template not yet created (Step 12).</p>"
            "</body></html>"
        )
    return html


@app.route("/debloat")
def debloat_page():
    html = _try_template("debloat.html")
    if html is None:
        return (
            "<html><body style='background:#111;color:#e6f1ff;font-family:sans-serif;padding:2rem'>"
            "<h1>HUD Control</h1><p>Control page template not yet created (Step 13).</p>"
            "</body></html>"
        )
    return html
