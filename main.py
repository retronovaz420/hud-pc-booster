"""HUD entry point — wires collector, fps, server, tray, overlay together."""

import os
import socket
import sys
import threading

from core import config, collector, fps, overlay, tray
from core.log import setup_logging, log
from web import api


def _port_in_use(port: int) -> bool:
    """Return True if the local port is already bound."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        s.close()
        return False
    except OSError:
        try:
            s.close()
        except Exception:
            pass
        return True


def main():
    # Guard against double-launch: if port is bound, another instance is running
    if _port_in_use(config.SERVER_PORT):
        print(f"[main] Port {config.SERVER_PORT} is already in use.")
        print("[main] Another HUD instance is probably running.")
        print("[main] Close it from the system tray, or kill it:")
        print("[main]   taskkill /F /IM python.exe   (dev)")
        print("[main]   taskkill /F /IM HUD.exe      (exe)")
        sys.exit(1)

    # Terminal preview before stdout is redirected
    print(f"[main] HUD v{config.APP_VERSION} starting...")
    print(f"[main] Web UI  ->  http://<PC-IP>:{config.SERVER_PORT}")
    print(f"[main] Log file -> {config.LOG_FILE}")
    print("[main] Stop via tray icon Quit, or Ctrl+C in this window")
    print()

    setup_logging()
    log(f"[main] HUD v{config.APP_VERSION} starting")
    log(f"[main] App data: {config.APP_DIR}")

    # Background threads
    try:
        collector.start()
        log("[main] collector started")
    except Exception as e:
        log(f"[main] collector failed: {e}")

    try:
        fps.start()
        log("[main] fps started")
    except Exception as e:
        log(f"[main] fps failed: {e}")

    # Flask server thread
    def run_server():
        try:
            api.app.run(
                host=config.SERVER_HOST,
                port=config.SERVER_PORT,
                debug=False,
                use_reloader=False,
                threaded=True,
            )
        except Exception as e:
            log(f"[main] flask err: {e}")

    threading.Thread(target=run_server, daemon=True, name="flask").start()
    log("[main] Flask server thread started")

    # Tray icon
    def on_quit():
        log("[main] quit requested from tray")
        try:
            fps.stop()
            collector.stop()
        except Exception:
            pass

    try:
        tray.start(on_quit=on_quit)
        log("[main] tray started")
    except Exception as e:
        log(f"[main] tray failed: {e}")

    # Optional auto-quit for testing (env var HUD_AUTOQUIT=<ms>)
    autoquit = 0
    env_autoquit = os.environ.get("HUD_AUTOQUIT")
    if env_autoquit:
        try:
            autoquit = int(env_autoquit)
            log(f"[main] autoquit: {autoquit} ms")
        except ValueError:
            pass

    # Overlay must run in the main thread (tkinter requirement)
    log("[main] starting overlay (main thread)")
    overlay.start(autoquit_ms=autoquit)

    # If overlay exits, clean up and return
    log("[main] overlay exited, shutting down")
    try:
        fps.stop()
        collector.stop()
    except Exception:
        pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[main] KeyboardInterrupt - shutting down")
        try:
            fps.stop()
            collector.stop()
        except Exception:
            pass
        sys.exit(0)
    except Exception as e:
        print(f"[main] FATAL: {e}")
        sys.exit(1)
