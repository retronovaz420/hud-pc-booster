"""Desktop overlay — icon-gauges, compact FPS, click-through."""

import ctypes
import threading
import tkinter as tk

from core import state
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


def _S(v):
    return max(1, int(round(v * state.get_scale())))


def _rrect(x1, y1, x2, y2, r, **kw):
    pts = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r,
           x2, y2-r, x2, y2, x2-r, y2, x1+r, y2,
           x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return _canvas.create_polygon(pts, smooth=True, **kw)


def _build():
    global _gauges, _stat_ids
    W = _S(390)
    H = _S(195)
    _root.geometry(f"{W}x{H}+20+20")
    _canvas.config(width=W, height=H)
    _canvas.delete("all")
    _gauges = {}
    _stat_ids = {}

    # Card
    _rrect(2, 2, W-2, H-2, _S(18), fill=CARD)
    _rrect(2, 2, W-2, H-2, _S(18), fill="", outline=LINE)

    # Header: dot + HUD + FPS pill
    _canvas.create_oval(_S(16), _S(11), _S(24), _S(19), fill=GREEN, outline="")
    _canvas.create_text(_S(30), _S(15), text="HUD", anchor="w",
                        fill="#8fd0ff", font=("Segoe UI", _S(9), "bold"))
    # FPS pill right side
    fps_x = W - _S(20)
    _canvas.create_text(fps_x, _S(15), text="⚡ 0 FPS", anchor="e",
                        fill=GREEN, font=("Segoe UI", _S(11), "bold"))

    # 3 icon-gauges
    GY = _S(72)
    GR = _S(28)
    xs = [_S(70), _S(195), _S(320)]

    def make_gauge(cx, cy, r, icon, label):
        _canvas.create_oval(cx-r, cy-r, cx+r, cy+r,
                             outline="#1a2431", width=max(2, _S(5)))
        arc = _canvas.create_arc(cx-r, cy-r, cx+r, cy+r,
                                  start=90, extent=-0.1, style="arc",
                                  outline=GREEN, width=max(2, _S(5)))
        # Icon in center
        _canvas.create_text(cx, cy - _S(2), text=icon,
                             fill=WHITE,
                             font=("Segoe UI Emoji", _S(18)))
        # Value below gauge
        val = _canvas.create_text(cx, cy + r + _S(10), text="0%",
                                   fill=WHITE,
                                   font=("Segoe UI", _S(12), "bold"))
        # Label below value
        _canvas.create_text(cx, cy + r + _S(24), text=label, fill=DIM,
                             font=("Segoe UI", _S(7), "bold"))
        return {"arc": arc, "val": val}

    _gauges["cpu"] = make_gauge(xs[0], GY, GR, "🧠", "CPU")
    _gauges["gpu"] = make_gauge(xs[1], GY, GR, "🎮", "GPU")
    _gauges["ram"] = make_gauge(xs[2], GY, GR, "💾", "RAM")

    # Bottom stats row — 4 icon pairs
    BY = _S(168)
    stat_cols = [
        ("🌡️", "ctemp_val", "0C", _S(50)),
        ("🔥", "temp_val", "0C", _S(148)),
        ("📊", "vram_val", "0MB", _S(246)),
        ("⚡", "power_val", "0W", _S(340)),
    ]
    for icon, key, default, x in stat_cols:
        _canvas.create_text(x, BY, text=icon, anchor="e",
                             fill=DIM, font=("Segoe UI Emoji", _S(10)))
        _stat_ids[key] = _canvas.create_text(x + _S(4), BY, text=default,
                                              anchor="w", fill=GREEN,
                                              font=("Consolas", _S(10), "bold"))

    # FPS text id for update
    _stat_ids["fps"] = _canvas.create_text(
        fps_x, _S(15), text="⚡ 0 FPS", anchor="e",
        fill=GREEN, font=("Segoe UI", _S(11), "bold")
    )


def _color_for(pct):
    if pct >= 85:
        return RED
    if pct >= 60:
        return YEL
    return GREEN


def _update_gauge(g, pct):
    pct = min(100, max(0, pct))
    if pct < 0.5:
        _canvas.itemconfig(g["arc"], state="hidden")
    else:
        _canvas.itemconfig(g["arc"], state="normal",
                           extent=-359.9 * pct / 100, outline=_color_for(pct))
    _canvas.itemconfig(g["val"], text=f"{pct:.0f}%")


def _tick():
    global _current_scale_applied
    if _root is None or _canvas is None:
        return
    try:
        cur_scale = state.get_scale()
        if _current_scale_applied != cur_scale:
            _build()
            _current_scale_applied = cur_scale

        m = state.snapshot_metrics()
        _update_gauge(_gauges["cpu"], m["cpu"])
        _update_gauge(_gauges["gpu"], m["gpu"])
        _update_gauge(_gauges["ram"], m["ram"])

        # Update stats
        _canvas.itemconfig(_stat_ids["fps"], text=f"⚡ {m['fps']} FPS")
        _canvas.itemconfig(_stat_ids["ctemp_val"], text=f"{m['ctemp']:.0f}C")
        _canvas.itemconfig(_stat_ids["temp_val"], text=f"{m['temp']:.0f}C")
        _canvas.itemconfig(_stat_ids["vram_val"], text=f"{m['vram']:.0f}MB")
        _canvas.itemconfig(_stat_ids["power_val"], text=f"{m['gpu_power']:.0f}W")
    except Exception as e:
        log(f"[overlay] tick err: {e}")

    if _root is not None:
        _root.after(1000, _tick)


def _setup_click_through():
    try:
        _root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(_root.winfo_id())
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        style |= 0x00080000 | 0x00000020
        ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
    except Exception as e:
        log(f"[overlay] click-through err: {e}")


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
        _root.attributes("-alpha", 0.88)
        _root.config(bg=KEY)
        _canvas = tk.Canvas(_root, bg=KEY, highlightthickness=0)
        _canvas.pack()

        _build()
        _current_scale_applied = state.get_scale()
        _setup_click_through()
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
