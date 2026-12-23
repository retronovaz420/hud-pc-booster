"""One-shot scripts — clean, repair, reset, snapshot.

Each script:
  title - display name
  desc  - short description
  cmd   - PowerShell that runs once (no check/revert needed)
"""

SCRIPTS = {
    # ── Cleanup (report freed MB) ─────────────────────────────
    "clean_temp": {
        "title": "Clean Temp Files",
        "desc": "User temp, Windows temp, prefetch",
        "cmd": r'''
            $b = (Get-PSDrive C).Free
            Remove-Item "$env:TEMP\*" -Recurse -Force -EA SilentlyContinue
            Remove-Item "C:\Windows\Temp\*" -Recurse -Force -EA SilentlyContinue
            Remove-Item "C:\Windows\Prefetch\*" -Force -EA SilentlyContinue
            $a = (Get-PSDrive C).Free
            "Temp cleaned - freed " + [math]::Round(($a-$b)/1MB,1) + " MB"
        ''',
    },
    "clean_update_cache": {
        "title": "Clean Windows Update Cache",
        "desc": "Frees GB after updates",
        "cmd": r'''
            $b = (Get-PSDrive C).Free
            Stop-Service wuauserv -Force -EA SilentlyContinue
            Remove-Item "C:\Windows\SoftwareDistribution\Download\*" -Recurse -Force -EA SilentlyContinue
            Start-Service wuauserv
            $a = (Get-PSDrive C).Free
            "Update cache cleaned - freed " + [math]::Round(($a-$b)/1MB,1) + " MB"
        ''',
    },
    "clean_delivery_opt": {
        "title": "Clear Delivery Optimization Cache",
        "desc": "Removes update delivery cache",
        "cmd": r'''
            $b = (Get-PSDrive C).Free
            Delete-DeliveryOptimizationCache -Force -EA SilentlyContinue
            $a = (Get-PSDrive C).Free
            "DO cache cleared - freed " + [math]::Round(($a-$b)/1MB,1) + " MB"
        ''',
    },
    "empty_recycle": {
        "title": "Empty Recycle Bin",
        "desc": "Wipes recycled files",
        "cmd": r'''
            $b = (Get-PSDrive C).Free
            Clear-RecycleBin -Force -EA SilentlyContinue
            $a = (Get-PSDrive C).Free
            "Recycle bin emptied - freed " + [math]::Round(($a-$b)/1MB,1) + " MB"
        ''',
    },
    "clear_shader_cache": {
        "title": "Clear DirectX Shader Cache",
        "desc": "Fixes stutter after driver update",
        "cmd": r'''
            $b = (Get-PSDrive C).Free
            Remove-Item "$env:LOCALAPPDATA\D3DSCache\*" -Recurse -Force -EA SilentlyContinue
            Remove-Item "$env:LOCALAPPDATA\AMD\DxCache\*" -Recurse -Force -EA SilentlyContinue
            $a = (Get-PSDrive C).Free
            "Shader caches cleared - freed " + [math]::Round(($a-$b)/1MB,1) + " MB"
        ''',
    },
    "clear_clipboard": {
        "title": "Clear Clipboard",
        "desc": "Wipe copied data",
        "cmd": 'Set-Clipboard -Value $null; "Clipboard cleared"',
    },
    # ── Network ───────────────────────────────────────────────
    "flush_dns": {
        "title": "Flush DNS",
        "desc": "Clear DNS resolver cache",
        "cmd": 'ipconfig /flushdns',
    },
    "reset_network": {
        "title": "Reset Network Stack",
        "desc": "Winsock + TCP/IP reset (reboot required)",
        "cmd": 'netsh winsock reset; netsh int ip reset; "Reset - reboot to finish"',
    },
    "disable_ipv6": {
        "title": "Disable IPv6",
        "desc": "Can reduce latency on some ISPs",
        "cmd": 'Disable-NetAdapterBinding -Name "*" -ComponentID ms_tcpip6; "IPv6 disabled"',
    },
    "enable_ipv6": {
        "title": "Enable IPv6",
        "desc": "Restore IPv6",
        "cmd": 'Enable-NetAdapterBinding -Name "*" -ComponentID ms_tcpip6; "IPv6 enabled"',
    },
    # ── Performance / power ──────────────────────────────────
    "disable_hpet": {
        "title": "Disable HPET",
        "desc": "Use TSC timers for lower latency (reboot required)",
        "cmd": 'bcdedit /deletevalue useplatformclock 2>$null; bcdedit /set disabledynamictick yes; "HPET disabled - reboot"',
    },
    "high_perf_plan": {
        "title": "High Performance Power Plan",
        "desc": "Switch immediately",
        "cmd": 'powercfg -setactive SCHEME_MIN; "Power plan set"',
    },
    # ── Repair ────────────────────────────────────────────────
    "sfc_scan": {
        "title": "SFC System Scan",
        "desc": "Repair corrupted system files (5-15 min)",
        "cmd": 'sfc /scannow',
    },
    "dism_cleanup": {
        "title": "DISM Component Cleanup",
        "desc": "Shrink WinSxS store (few minutes)",
        "cmd": 'DISM /Online /Cleanup-Image /StartComponentCleanup',
    },
    "dism_restore": {
        "title": "DISM RestoreHealth",
        "desc": "Repair component store (5-15 min)",
        "cmd": 'DISM /Online /Cleanup-Image /RestoreHealth',
    },
    "reset_search_index": {
        "title": "Reset Windows Search Index",
        "desc": "Rebuild Start menu index",
        "cmd": r'''
            Stop-Service WSearch -Force -EA SilentlyContinue
            Remove-Item "C:\ProgramData\Microsoft\Search\Data\Applications\Windows\*" -Recurse -Force -EA SilentlyContinue
            Start-Service WSearch
            "Search index reset"
        ''',
    },
    # ── Safety ────────────────────────────────────────────────
    "create_restore_point": {
        "title": "Create Restore Point",
        "desc": "Manual safety snapshot",
        "cmd": r"$k='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'; New-Item -Path $k -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty -Path $k -Name 'SystemRestorePointCreationFrequency' -Value 0 -Type DWord -Force -EA SilentlyContinue; Enable-ComputerRestore -Drive 'C:\' -EA SilentlyContinue; Checkpoint-Computer -Description 'HUD manual backup' -RestorePointType MODIFY_SETTINGS -EA SilentlyContinue; 'Restore point created'",
    },
}


def script_names() -> list:
    """Return all available script keys, sorted."""
    return sorted(SCRIPTS.keys())


def script_info(name: str):
    """Return (title, desc) for a script, or None if unknown."""
    s = SCRIPTS.get(name)
    if not s:
        return None
    return s["title"], s["desc"]
