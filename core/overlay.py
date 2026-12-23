"""Desktop overlay v2 — icon-gauges, drag, settings-driven."""

import ctypes
import threading
import tkinter as tk

from core import features, state
from core.log import log

KEY   = "#010203"
CARD  = "#0c1218"
LINE  = "#1e2a38"
DIM   = "#7b8ea3"
GREEN = "#39d98a"
YEL   = "#f0c23b"
RED   = "#ff5b5b"
WHITE = "#e6f1ff"

_root = None
_canvas = None
_gauges = {}
_stat_ids = {}
_current_scale_applied = None
_started = False
_start_lock = threading.Lock()
_drag_offset = [0, 0]
_last_settings_hash = None


def _S(v):
    return max(1, int(round(v * state.get_scale())))


def _rrect(x1, y1, x2, y2, r, **kw):
    pts = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r,
           x2, y2-r, x2, y2, x2-r, y2, x1+r, y2,
           x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return _canvas.create_polygon(pts, smooth=True, **kw)


def _build():
    global _gauges, _stat_ids
    W = _S(360)
    H = _S(185)
    _root.geometry(f"{W}x{H}")
    _canvas.config(width=W, height=H)
    _canvas.delete("all")
    _gauges = {}
    _stat_ids = {}

    _rrect(2, 2, W-2, H-2, _S(18), fill=CARD)
    _rrect(2, 2, W-2, H-2, _S(18), fill="", outline=LINE)

    # Header row: dot + HUD + version + FPS
    _canvas.create_oval(_S(14), _S(11), _S(22), _S(19), fill=GREEN, outline="")
    _canvas.create_text(_S(28), _S(15), text="HUD", anchor="w",
                        fill="#8fd0ff", font=("Segoe UI", _S(9), "bold"))
    _canvas.create_text(_S(62), _S(15), text="v0.1", anchor="w",
                        fill=DIM, font=("Segoe UI", _S(7)))
    _stat_ids["fps"] = _canvas.create_text(
        W - _S(16), _S(15), text="⚡ 0 FPS", anchor="e",
        fill=GREEN, font=("Segoe UI", _S(10), "bold"))

    # 3 icon-gauges
    GY = _S(72)
    GR = _S(26)
    xs = [_S(65), _S(180), _S(295)]

    def make_gauge(cx, cy, r, icon, label):
        _canvas.create_oval(cx-r, cy-r, cx+r, cy+r,
                             outline="#1a2431", width=max(2, _S(5)))
        arc = _canvas.create_arc(cx-r, cy-r, cx+r, cy+r,
                                  start=90, extent=-0.1, style="arc",
                                  outline=GREEN, width=max(2, _S(5)))
        _canvas.create_text(cx, cy - _S(2), text=icon,
                             fill=WHITE, font=("Segoe UI Emoji", _S(16)))
        val = _canvas.create_text(cx, cy + r + _S(10), text="0%",
                                   fill=WHITE, font=("Segoe UI", _S(11), "bold"))
        _canvas.create_text(cx, cy + r + _S(22), text=label, fill=DIM,
                             font=("Segoe UI", _S(7), "bold"))
        return {"arc": arc, "val": val}

    _gauges["cpu"] = make_gauge(xs[0], GY, GR, "🧠", "CPU")
    _gauges["gpu"] = make_gauge(xs[1], GY, GR, "🎮", "GPU")
    _gauges["ram"] = make_gauge(xs[2], GY, GR, "💾", "RAM")

    # Bottom stats row
    BY = _S(160)
    stat_cols = [
        ("🌡️", "ctemp_val", _S(50)),
        ("🔥", "temp_val", _S(140)),
        ("📊", "vram_val", _S(230)),
        ("⚡", "power_val", _S(322)),
    ]
    for icon, key, x in stat_cols:
        _canvas.create_text(x, BY, text=icon, anchor="e",
                             fill=DIM, font=("Segoe UI Emoji", _S(10)))
        _stat_ids[key] = _canvas.create_text(x + _S(4), BY, text="0",
                                              anchor="w", fill=GREEN,
                                              font=("Consolas", _S(10), "bold"))


def _color_for(pct):
    if pct >= 85: return RED
    if pct >= 60: return YEL
    return GREEN


def _update_gauge(g, pct):
    pct = min(100, max(0, pct))
    if pct < 0.5:
        _canvas.itemconfig(g["arc"], state="hidden")
    else:
        _canvas.itemconfig(g["arc"], state="normal",
                           extent=-359.9 * pct / 100, outline=_color_for(pct))
    _canvas.itemconfig(g["val"], text=f"{pct:.0f}%")


def _apply_settings():
    """Read settings and apply position + opacity."""
    global _last_settings_hash
    try:
        s = features.load_settings()
        pos = (s.get("overlay_x", 20), s.get("overlay_y", 20))
        op = max(0.2, min(1.0, s.get("overlay_opacity", 0.88)))
        key = (pos, op)
        if key == _last_settings_hash:
            return
        _last_settings_hash = key
        x = max(0, min(4000, pos[0]))
        y = max(0, min(3000, pos[1]))
        _root.geometry(f"+{x}+{y}")
        _root.attributes("-alpha", op)
    except Exception as e:
        log(f"[overlay] apply_settings err: {e}")


def _tick():
    global _current_scale_applied
    if _root is None or _canvas is None:
        return
    try:
        cur_scale = state.get_scale()
        if _current_scale_applied != cur_scale:
            _build()
            _current_scale_applied = cur_scale

        _apply_settings()

        m = state.snapshot_metrics()
        _update_gauge(_gauges["cpu"], m["cpu"])
        _update_gauge(_gauges["gpu"], m["gpu"])
        _update_gauge(_gauges["ram"], m["ram"])
        _canvas.itemconfig(_stat_ids["fps"], text=f"⚡ {m['fps']} FPS")
        _canvas.itemconfig(_stat_ids["ctemp_val"], text=f"{m['ctemp']:.0f}°C")
        _canvas.itemconfig(_stat_ids["temp_val"], text=f"{m['temp']:.0f}°C")
        _canvas.itemconfig(_stat_ids["vram_val"], text=f"{m['vram']:.0f}MB")
        _canvas.itemconfig(_stat_ids["power_val"], text=f"{m['gpu_power']:.0f}W")
    except Exception as e:
        log(f"[overlay] tick err: {e}")
    if _root is not None:
        _root.after(1000, _tick)


def _setup_click_through(enabled=True):
    try:
        _root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(_root.winfo_id())
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        style |= 0x00080000  # WS_EX_LAYERED
        if enabled:
            style |= 0x00000020   # WS_EX_TRANSPARENT (click-through)
        else:
            style &= ~0x00000020  # remove click-through (draggable)
        ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
    except Exception as e:
        log(f"[overlay] click-through err: {e}")


def set_interactive(enabled):
    """Toggle click-through. enabled=True means interactive (draggable)."""
    if _root is None:
        return
    try:
        _setup_click_through(enabled=not enabled)
        if enabled:
            _canvas.bind("<Button-1>", _on_press)
            _canvas.bind("<B1-Motion>", _on_drag)
            _canvas.bind("<ButtonRelease-1>", _on_release)
            _root.config(cursor="fleur")
        else:
            _canvas.unbind("<Button-1>")
            _canvas.unbind("<B1-Motion>")
            _canvas.unbind("<ButtonRelease-1>")
            _root.config(cursor="")
    except Exception as e:
        log(f"[overlay] set_interactive err: {e}")


def _on_press(e):
    _drag_offset[0] = e.x
    _drag_offset[1] = e.y


def _on_drag(e):
    if _root is None:
        return
    x = _root.winfo_x() + (e.x - _drag_offset[0])
    y = _root.winfo_y() + (e.y - _drag_offset[1])
    _root.geometry(f"+{x}+{y}")


def _on_release(e):
    if _root is None:
        return
    try:
        s = features.load_settings()
        s["overlay_x"] = _root.winfo_x()
        s["overlay_y"] = _root.winfo_y()
        features.save_settings(s)
        log(f"[overlay] saved position: {s['overlay_x']},{s['overlay_y']}")
    except Exception as e:
        log(f"[overlay] save position err: {e}")


def start(autoquit_ms=0):
    global _root, _canvas, _current_scale_applied, _started
    with _start_lock:
        if _started:
            return
        _started = True

    try:
        _root = tk.Tk()
        _root.overrideredirect(True)
        _root.attributes("-topmost", True)
        _root.attributes("-transparentcolor", KEY)
        _root.config(bg=KEY)
        _canvas = tk.Canvas(_root, bg=KEY, highlightthickness=0)
        _canvas.pack()

        _build()
        _current_scale_applied = state.get_scale()
        _setup_click_through(enabled=True)
        _apply_settings()
        _tick()

        if autoquit_ms > 0:
            _root.after(autoquit_ms, _stop)

        log("[overlay] started")
        _root.mainloop()
    except Exception as e:
        log(f"[overlay] start err: {e}")
    finally:
        try:
            if _root is not None:
                _root.destroy()
        except Exception:
            pass
        _root = None
        _canvas = None
        _started = False


def _stop():
    try:
        if _root is not None:
            _root.quit()
    except Exception:
        pass


def set_visible(show):
    if _root is None:
        return
    try:
        if show:
            _root.after(0, _root.deiconify)
        else:
            _root.after(0, _root.withdraw)
    except Exception as e:
        log(f"[overlay] set_visible err: {e}")
