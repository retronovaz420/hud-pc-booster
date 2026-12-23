"""PowerShell execution helper and restore-point creation."""

import os
import subprocess
import tempfile
import time

from core import config

CREATE_NO_WINDOW = 0x08000000
LAST_RESTORE = {"time": 0.0}


def _run_ps(script: str, timeout: int = 60):
    """Run a PowerShell script; return (stdout, stderr, returncode).

    Prepends $ErrorActionPreference='Stop' so un-guarded errors are
    terminating and produce rc != 0. Commands with explicit
    -EA SilentlyContinue still continue (the override is per-command).
    """
    full_script = "$ErrorActionPreference = 'Stop'\n" + script
    with tempfile.NamedTemporaryFile(
        "w", suffix=".ps1", delete=False, encoding="utf-8"
    ) as f:
        f.write(full_script)
        path = f.name
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
        )
        return (r.stdout or "").strip(), (r.stderr or "").strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", "timeout", -1
    except Exception as e:
        return "", str(e), -1
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


_RESTORE_SCRIPT = r"""
$k='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'
New-Item -Path $k -Force -EA SilentlyContinue | Out-Null
Set-ItemProperty -Path $k -Name 'SystemRestorePointCreationFrequency' -Value 0 -Type DWord -Force -EA SilentlyContinue
Enable-ComputerRestore -Drive 'C:\' -EA SilentlyContinue
Checkpoint-Computer -Description 'HUD auto backup' -RestorePointType MODIFY_SETTINGS -EA Stop
'restore-ok'
"""


def ensure_restore_point(force: bool = False) -> bool:
    """Create a system restore point if allowed by config + cooldown.

    Returns True if the restore point was actually created, False otherwise.
    - Respects config.AUTO_RESTORE (unless force=True)
    - Respects config.RESTORE_COOLDOWN (seconds since last restore point)
    """
    if not config.AUTO_RESTORE and not force:
        return False
    now = time.time()
    if not force and now - LAST_RESTORE["time"] < config.RESTORE_COOLDOWN:
        return False
    _, _, rc = _run_ps(_RESTORE_SCRIPT, timeout=180)
    LAST_RESTORE["time"] = now
    return rc == 0
