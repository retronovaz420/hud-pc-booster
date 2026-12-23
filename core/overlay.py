"""Desktop overlay — tkinter gauges, click-through, transparent background."""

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
    W = _S(340)
    H = _S(175)
    _root.geometry(f"{W}x{H}+20+20")
    _canvas.config(width=W, height=H)
    _canvas.delete("all")
    _gauges = {}
    _stat_ids = {}

    _rrect(2, 2, W-2, H-2, _S(20), fill=CARD)
    _rrect(2, 2, W-2, H-2, _S(20), fill="", outline=LINE)

    GY = _S(48)
    GR = _S(24)
    xs = [_S(60), _S(170), _S(280)]

    def make_gauge(cx, cy, r, label):
        _canvas.create_oval(cx-r, cy-r, cx+r, cy+r,
                             outline="#1a2431", width=max(2, _S(5)))
        arc = _canvas.create_arc(cx-r, cy-r, cx+r, cy+r,
                                  start=90, extent=-0.1, style="arc",
                                  outline=GREEN, width=max(2, _S(5)))
        val = _canvas.create_text(cx, cy, text="--", fill=WHITE,
                                   font=("Segoe UI", max(8, _S(11)), "bold"))
        _canvas.create_text(cx, cy + r + _S(10), text=label, fill=DIM,
                             font=("Segoe UI", max(7, _S(8)), "bold"))
        return {"arc": arc, "val": val}

    _gauges["cpu"] = make_gauge(xs[0], GY, GR, "CPU")
    _gauges["gpu"] = make_gauge(xs[1], GY, GR, "GPU")
    _gauges["ram"] = make_gauge(xs[2], GY, GR, "RAM")

    cols = [(_S(16), _S(160)), (_S(180), _S(324))]
    rows_y = [_S(112), _S(146)]
    items = [("vram", 0, 0), ("fps", 0, 1), ("ctemp", 1, 0), ("temp", 1, 1)]
    labels = {"vram": "VRAM", "fps": "FPS", "ctemp": "CPU C", "temp": "GPU C"}

    for key, row, col in items:
        lx, vx = cols[col]
        y = rows_y[row]
        _canvas.create_text(lx, y, text=labels[key], anchor="w", fill=DIM,
                             font=("Segoe UI", max(7, _S(8)), "bold"))
        _stat_ids[key] = _canvas.create_text(vx, y, text="--", anchor="e",
                                              fill=GREEN,
                                              font=("Consolas", max(9, _S(10)), "bold"))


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
        _canvas.itemconfig(_stat_ids["vram"], text=f"{m['vram']:.0f}MB")
        _canvas.itemconfig(_stat_ids["fps"], text=f"{m['fps']}")
        _canvas.itemconfig(_stat_ids["ctemp"], text=f"{m['ctemp']:.0f}C")
        _canvas.itemconfig(_stat_ids["temp"], text=f"{m['temp']:.0f}C")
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
        _root.attributes("-alpha", 0.86)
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
