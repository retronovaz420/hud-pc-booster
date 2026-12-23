"""System tray icon with Show/Hide/Unlock/Lock/Quit."""

import os
import threading

from core.log import log

_icon = None
_started = False
_start_lock = threading.Lock()
_is_unlocked = False


def _img():
    from PIL import Image, ImageDraw
    img = Image.new('RGB', (64, 64), '#0c1218')
    d = ImageDraw.Draw(img)
    d.ellipse((14, 14, 50, 50), fill='#39d98a')
    return img


def start(on_quit=None):
    global _icon, _started
    with _start_lock:
        if _started:
            return
        _started = True

    try:
        import pystray
        from core import overlay, state

        def show(icon, item):
            state.set_overlay_visible(True)
            overlay.set_visible(True)

        def hide(icon, item):
            state.set_overlay_visible(False)
            overlay.set_visible(False)

        def unlock(icon, item):
            global _is_unlocked
            overlay.set_visible(True)
            state.set_overlay_visible(True)
            overlay.set_interactive(True)
            _is_unlocked = True
            log("[tray] overlay unlocked - drag to reposition")

        def lock(icon, item):
            global _is_unlocked
            overlay.set_interactive(False)
            _is_unlocked = False
            log("[tray] overlay locked - click-through restored")

        def quit_app(icon, item):
            try:
                icon.stop()
            except Exception:
                pass
            try:
                if on_quit:
                    on_quit()
            except Exception:
                pass
            os._exit(0)

        _icon = pystray.Icon(
            "HUD",
            _img(),
            "HUD - right-click for menu",
            menu=pystray.Menu(
                pystray.MenuItem("Show Overlay", show),
                pystray.MenuItem("Hide Overlay", hide),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Unlock Overlay (drag)", unlock),
                pystray.MenuItem("Lock Overlay (click-through)", lock),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Quit", quit_app),
            )
        )
        threading.Thread(target=_icon.run, daemon=True, name="tray").start()
        log("[tray] started")
    except Exception as e:
        log(f"[tray] init err: {e}")


def stop():
    global _icon, _started
    try:
        if _icon is not None:
            _icon.stop()
    except Exception:
        pass
    _icon = None
    _started = False
