"""Desktop overlay — custom icon-fill gauges (no emoji), drag, settings."""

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
STROKE = "#2a3644"

_root = None
_canvas = None
_icon_ids = {}
_stat_ids = {}
_current_scale_applied = None
_started = False
_start_lock = threading.Lock()
_drag_offset = [0, 0]
_last_settings_hash = None


def _S(v):
    return max(1, int(round(v * state.get_scale())))


def _color_for(pct):
    if pct >= 85: return RED
    if pct >= 60: return YEL
    return GREEN


def _rrect(x1, y1, x2, y2, r, **kw):
    pts = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r,
           x2, y2-r, x2, y2, x2-r, y2, x1+r, y2,
           x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return _canvas.create_polygon(pts, smooth=True, **kw)


def _draw_cpu_icon(cx, cy, size):
    """CPU chip — rectangle body + 3 pins each side. Returns (fill_rect_id, value_id, label_pos)."""
    half = size / 2
    x1, y1 = cx - half, cy - half
    x2, y2 = cx + half, cy + half

    # Fill rectangle (bottom portion) — initially 0 height
    fill_id = _canvas.create_rectangle(x1, y2, x2, y2, fill=GREEN, outline="")

    # Outline
    _canvas.create_rectangle(x1, y1, x2, y2, outline=STROKE, width=2)

    # Pins — 3 top, 3 bottom
    pin_h = size * 0.18
    for off in (-size*0.28, 0, size*0.28):
        _canvas.create_line(cx+off, y1-pin_h, cx+off, y1, fill=STROKE, width=2)
        _canvas.create_line(cx+off, y2, cx+off, y2+pin_h, fill=STROKE, width=2)

    # Value below
    val_id = _canvas.create_text(cx, y2 + pin_h + _S(14), text="0%",
                                  fill=WHITE, font=("Segoe UI", _S(11), "bold"))
    # Label further below
    _canvas.create_text(cx, y2 + pin_h + _S(28), text="CPU",
                         fill=DIM, font=("Segoe UI", _S(7), "bold"))

    return {
        "fill": fill_id,
        "val": val_id,
        "x1": x1, "y1": y1, "x2": x2, "y2": y2,
    }


def _draw_gpu_icon(cx, cy, size):
    """GPU card — wider body + fan circle."""
    w = size * 1.4
    h = size * 0.9
    x1, y1 = cx - w/2, cy - h/2
    x2, y2 = cx + w/2, cy + h/2

    fill_id = _canvas.create_rectangle(x1, y2, x2, y2, fill=GREEN, outline="")

    # Body
    _canvas.create_rectangle(x1, y1, x2, y2, outline=STROKE, width=2)

    # Fan — circle + inner + blades
    fan_r = h * 0.32
    fan_cx = x1 + w * 0.28
    fan_cy = cy
    _canvas.create_oval(fan_cx-fan_r, fan_cy-fan_r, fan_cx+fan_r, fan_cy+fan_r,
                        outline=STROKE, width=2)
    _canvas.create_oval(fan_cx-fan_r*0.3, fan_cy-fan_r*0.3,
                        fan_cx+fan_r*0.3, fan_cy+fan_r*0.3,
                        outline=STROKE, width=2)
    _canvas.create_line(fan_cx, fan_cy-fan_r*0.9, fan_cx, fan_cy+fan_r*0.9,
                        fill=STROKE, width=2)
    _canvas.create_line(fan_cx-fan_r*0.9, fan_cy, fan_cx+fan_r*0.9, fan_cy,
                        fill=STROKE, width=2)

    # Slot connector bottom
    slot_w = w * 0.3
    slot_h = size * 0.14
    _canvas.create_rectangle(x2 - slot_w, y2, x2, y2 + slot_h,
                             outline=STROKE, width=2)

    val_id = _canvas.create_text(cx, y2 + slot_h + _S(14), text="0%",
                                  fill=WHITE, font=("Segoe UI", _S(11), "bold"))
    _canvas.create_text(cx, y2 + slot_h + _S(28), text="GPU",
                         fill=DIM, font=("Segoe UI", _S(7), "bold"))

    return {
        "fill": fill_id,
        "val": val_id,
        "x1": x1, "y1": y1, "x2": x2, "y2": y2,
    }


def _draw_ram_icon(cx, cy, size):
    """RAM stick — wide thin body + vertical chip lines."""
    w = size * 1.5
    h = size * 0.55
    x1, y1 = cx - w/2, cy - h/2
    x2, y2 = cx + w/2, cy + h/2

    fill_id = _canvas.create_rectangle(x1, y2, x2, y2, fill=GREEN, outline="")

    _canvas.create_rectangle(x1, y1, x2, y2, outline=STROKE, width=2)

    # Vertical chip divider lines
    for i in range(6):
        px = x1 + w * (0.16 + i * 0.14)
        _canvas.create_line(px, y1, px, y2, fill=STROKE, width=2)

    val_id = _canvas.create_text(cx, y2 + _S(14), text="0%",
                                  fill=WHITE, font=("Segoe UI", _S(11), "bold"))
    _canvas.create_text(cx, y2 + _S(28), text="RAM",
                         fill=DIM, font=("Segoe UI", _S(7), "bold"))

    return {
        "fill": fill_id,
        "val": val_id,
        "x1": x1, "y1": y1, "x2": x2, "y2": y2,
    }


def _build():
    global _icon_ids, _stat_ids
    W = _S(390)
    H = _S(210)
    _root.geometry(f"{W}x{H}")
    _canvas.config(width=W, height=H)
    _canvas.delete("all")
    _icon_ids = {}
    _stat_ids = {}

    # Card background + border
    _rrect(2, 2, W-2, H-2, _S(16), fill=CARD)
    _rrect(2, 2, W-2, H-2, _S(16), fill="", outline=LINE)

    # Header row
    _canvas.create_oval(_S(14), _S(11), _S(22), _S(19), fill=GREEN, outline="")
    _canvas.create_text(_S(28), _S(15), text="HUD", anchor="w",
                        fill="#8fd0ff", font=("Segoe UI", _S(9), "bold"))
    _canvas.create_text(_S(62), _S(15), text="v0.1", anchor="w",
                        fill=DIM, font=("Segoe UI", _S(7)))
    _stat_ids["fps"] = _canvas.create_text(
        W - _S(14), _S(15), text="0 FPS", anchor="e",
        fill=GREEN, font=("Segoe UI", _S(10), "bold"))

    # Icon row
    ICON_SIZE = _S(46)
    CY = _S(82)
    CX_LIST = [_S(70), _S(195), _S(320)]

    _icon_ids["cpu"] = _draw_cpu_icon(CX_LIST[0], CY, ICON_SIZE)
    _icon_ids["gpu"] = _draw_gpu_icon(CX_LIST[1], CY, ICON_SIZE)
    _icon_ids["ram"] = _draw_ram_icon(CX_LIST[2], CY, ICON_SIZE)

    # Bottom stats
    BY = _S(190)
    stat_items = [
        ("CPU", "ctemp_val", _S(70)),
        ("GPU", "temp_val", _S(165)),
        ("VRAM", "vram_val", _S(250)),
        ("PWR", "power_val", _S(340)),
    ]
    for label, key, x in stat_items:
        _stat_ids[key] = _canvas.create_text(x, BY, text="0",
                                              fill=GREEN,
                                              font=("Consolas", _S(9), "bold"))


def _apply_settings():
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


def _update_icon(icon_info, pct):
    """Update fill rect height + value text + color based on pct."""
    if not icon_info:
        return
    pct = max(0, min(100, pct))
    x1, y1, x2, y2 = icon_info["x1"], icon_info["y1"], icon_info["x2"], icon_info["y2"]
    body_h = y2 - y1
    fill_h = (pct / 100) * body_h
    fill_y = y2 - fill_h
    color = _color_for(pct)
    try:
        _canvas.coords(icon_info["fill"], x1, fill_y, x2, y2)
        _canvas.itemconfig(icon_info["fill"], fill=color)
        _canvas.itemconfig(icon_info["val"], text=f"{pct:.0f}%")
    except Exception:
        pass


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
        _update_icon(_icon_ids.get("cpu"), m["cpu"])
        _update_icon(_icon_ids.get("gpu"), m["gpu"])
        _update_icon(_icon_ids.get("ram"), m["ram"])

        _canvas.itemconfig(_stat_ids["fps"], text=f"{m['fps']} FPS")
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
        style |= 0x00080000
        if enabled:
            style |= 0x00000020
        else:
            style &= ~0x00000020
        ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
    except Exception as e:
        log(f"[overlay] click-through err: {e}")


def set_interactive(enabled):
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
