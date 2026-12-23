"""Tweak definitions — Windows tweaks with check/apply/revert.

Each tweak:
  title   - display name shown on the phone
  desc    - short description
  check   - PowerShell expression returning True if the tweak is applied
  apply   - PowerShell to enable the tweak
  revert  - PowerShell to disable it (back to Windows default)
Optional:
  requires - "win11" for tweaks that only work on Windows 11
"""

import sys


def is_win11() -> bool:
    """True on Windows 11 (build >= 22000), False on Windows 10."""
    try:
        return sys.getwindowsversion().build >= 22000
    except AttributeError:
        return False


TWEAKS = {
    # ── Taskbar ────────────────────────────────────────────────
    "search_box": {
        "title": "Taskbar Search Box",
        "desc": "Hide the Windows search box on taskbar",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -EA SilentlyContinue).SearchboxTaskbarMode -eq 0",
        "apply": "New-Item -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -Name SearchboxTaskbarMode -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -Name SearchboxTaskbarMode -Value 2 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "taskbar_align": {
        "title": "Taskbar Left Align",
        "desc": "Move taskbar icons to the left (Win11 only)",
        "requires": "win11",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -EA SilentlyContinue).TaskbarAl -eq 0",
        "apply": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name TaskbarAl -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name TaskbarAl -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "taskview_btn": {
        "title": "Task View Button",
        "desc": "Hide Task View button on taskbar",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -EA SilentlyContinue).ShowTaskViewButton -eq 0",
        "apply": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name ShowTaskViewButton -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name ShowTaskViewButton -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "chat_btn": {
        "title": "Chat / Teams Button",
        "desc": "Hide Chat icon on taskbar (Win11 only)",
        "requires": "win11",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -EA SilentlyContinue).TaskbarMn -eq 0",
        "apply": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name TaskbarMn -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name TaskbarMn -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "widgets": {
        "title": "Widgets",
        "desc": "Remove Widgets from taskbar (Win11 only)",
        "requires": "win11",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -EA SilentlyContinue).TaskbarDa -eq 0",
        "apply": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name TaskbarDa -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' -Name TaskbarDa -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    # ── Telemetry ──────────────────────────────────────────────
    "telemetry_services": {
        "title": "Telemetry Services",
        "desc": "Disable DiagTrack + dmwappushservice",
        "check": "(Get-Service DiagTrack -EA SilentlyContinue).StartType -eq 'Disabled' -and (Get-Service dmwappushservice -EA SilentlyContinue).StartType -eq 'Disabled'",
        "apply": "Stop-Service DiagTrack -Force -EA SilentlyContinue; Set-Service DiagTrack -StartupType Disabled -EA SilentlyContinue; Stop-Service dmwappushservice -Force -EA SilentlyContinue; Set-Service dmwappushservice -StartupType Disabled -EA SilentlyContinue; 'ok'",
        "revert": "Set-Service DiagTrack -StartupType Automatic -EA SilentlyContinue; Start-Service DiagTrack -EA SilentlyContinue; Set-Service dmwappushservice -StartupType Manual -EA SilentlyContinue; 'ok'",
    },
    "telemetry_registry": {
        "title": "Telemetry Level",
        "desc": "Set Windows telemetry to Security (0)",
        "check": "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\DataCollection' -EA SilentlyContinue).AllowTelemetry -eq 0",
        "apply": "New-Item -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\DataCollection' -Force -EA SilentlyContinue | Out-Null; Set-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\DataCollection' -Name AllowTelemetry -Value 0 -Type DWord -Force -EA SilentlyContinue; 'ok'",
        "revert": "Remove-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\DataCollection' -Name AllowTelemetry -EA SilentlyContinue; 'ok'",
    },
    "telemetry_tasks": {
        "title": "Telemetry Scheduled Tasks",
        "desc": "Disable telemetry tasks",
        "check": "$t=Get-ScheduledTask -TaskName 'Microsoft Compatibility Appraiser' -EA SilentlyContinue|Select -First 1; $t -ne $null -and $t.State -eq 'Disabled'",
        "apply": "foreach($t in 'Microsoft Compatibility Appraiser','ProgramDataUpdater','Proxy','Consolidator','DmClient','DmClientOnScenarioDownload'){Get-ScheduledTask -TaskName $t -EA SilentlyContinue|Disable-ScheduledTask -EA SilentlyContinue|Out-Null};'ok'",
        "revert": "foreach($t in 'Microsoft Compatibility Appraiser','ProgramDataUpdater','Proxy','Consolidator','DmClient','DmClientOnScenarioDownload'){Get-ScheduledTask -TaskName $t -EA SilentlyContinue|Enable-ScheduledTask -EA SilentlyContinue|Out-Null};'ok'",
    },
    "activity_history": {
        "title": "Activity History",
        "desc": "Disable timeline / activity feed",
        "check": "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -EA SilentlyContinue).EnableActivityFeed -eq 0",
        "apply": "New-Item -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Name EnableActivityFeed -Value 0 -Type DWord -Force -EA SilentlyContinue; Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Name PublishUserActivities -Value 0 -Type DWord -Force -EA SilentlyContinue; Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Name UploadUserActivities -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Remove-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Name EnableActivityFeed -EA SilentlyContinue; Remove-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Name PublishUserActivities -EA SilentlyContinue; Remove-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Name UploadUserActivities -EA SilentlyContinue;'ok'",
    },
    "feedback": {
        "title": "Feedback Frequency",
        "desc": "Stop Windows asking for feedback",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Siuf\\Rules' -EA SilentlyContinue).NumberOfSIUFInPeriod -eq 0",
        "apply": "New-Item -Path 'HKCU:\\Software\\Microsoft\\Siuf\\Rules' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Siuf\\Rules' -Name NumberOfSIUFInPeriod -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Remove-ItemProperty 'HKCU:\\Software\\Microsoft\\Siuf\\Rules' -Name NumberOfSIUFInPeriod -EA SilentlyContinue;'ok'",
    },
    "tailored_experiences": {
        "title": "Tailored Experiences",
        "desc": "Disable personalized tips and suggestions",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Privacy' -EA SilentlyContinue).TailoredExperiencesWithDiagnosticDataEnabled -eq 0",
        "apply": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Privacy' -Name TailoredExperiencesWithDiagnosticDataEnabled -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Privacy' -Name TailoredExperiencesWithDiagnosticDataEnabled -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "location": {
        "title": "Location Tracking",
        "desc": "Disable location services",
        "check": "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\CapabilityAccessManager\\ConsentStore\\location' -EA SilentlyContinue).Value -eq 'Deny'",
        "apply": "Set-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\CapabilityAccessManager\\ConsentStore\\location' -Name Value -Value 'Deny' -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\CapabilityAccessManager\\ConsentStore\\location' -Name Value -Value 'Allow' -Force -EA SilentlyContinue;'ok'",
    },
    "error_reporting": {
        "title": "Windows Error Reporting",
        "desc": "Disable WerSvc crash upload",
        "check": "(Get-Service WerSvc -EA SilentlyContinue).StartType -eq 'Disabled'",
        "apply": "Stop-Service WerSvc -Force -EA SilentlyContinue; Set-Service WerSvc -StartupType Disabled -EA SilentlyContinue;'ok'",
        "revert": "Set-Service WerSvc -StartupType Manual -EA SilentlyContinue;'ok'",
    },
    # ── Privacy ────────────────────────────────────────────────
    "advertising_id": {
        "title": "Advertising ID",
        "desc": "Disable app tracking for targeted ads",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\AdvertisingInfo' -EA SilentlyContinue).Enabled -eq 0",
        "apply": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\AdvertisingInfo' -Name Enabled -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\AdvertisingInfo' -Name Enabled -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "bing_search": {
        "title": "Bing Web Search",
        "desc": "Disable Bing in Start menu",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -EA SilentlyContinue).BingSearchEnabled -eq 0",
        "apply": "New-Item -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -Name BingSearchEnabled -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Search' -Name BingSearchEnabled -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "cortana": {
        "title": "Cortana",
        "desc": "Disable Cortana voice assistant",
        "check": "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Search' -EA SilentlyContinue).AllowCortana -eq 0",
        "apply": "New-Item -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Search' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Search' -Name AllowCortana -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Remove-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Search' -Name AllowCortana -EA SilentlyContinue;'ok'",
    },
    "copilot": {
        "title": "Windows Copilot",
        "desc": "Disable Copilot AI assistant (Win11 only)",
        "requires": "win11",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Policies\\Microsoft\\Windows\\WindowsCopilot' -EA SilentlyContinue).TurnOffWindowsCopilot -eq 1",
        "apply": "New-Item -Path 'HKCU:\\Software\\Policies\\Microsoft\\Windows\\WindowsCopilot' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKCU:\\Software\\Policies\\Microsoft\\Windows\\WindowsCopilot' -Name TurnOffWindowsCopilot -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Remove-ItemProperty 'HKCU:\\Software\\Policies\\Microsoft\\Windows\\WindowsCopilot' -Name TurnOffWindowsCopilot -EA SilentlyContinue;'ok'",
    },
    "recall": {
        "title": "Windows Recall",
        "desc": "Disable Recall AI data analysis (Win11 only)",
        "requires": "win11",
        "check": "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsAI' -EA SilentlyContinue).DisableAIDataAnalysis -eq 1",
        "apply": "New-Item -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsAI' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsAI' -Name DisableAIDataAnalysis -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Remove-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsAI' -Name DisableAIDataAnalysis -EA SilentlyContinue;'ok'",
    },
    # ── Performance ────────────────────────────────────────────
    "game_dvr": {
        "title": "Game DVR / Game Bar",
        "desc": "Disable background game recording",
        "check": "(Get-ItemProperty 'HKCU:\\System\\GameConfigStore' -EA SilentlyContinue).GameDVR_Enabled -eq 0",
        "apply": "Set-ItemProperty 'HKCU:\\System\\GameConfigStore' -Name GameDVR_Enabled -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\System\\GameConfigStore' -Name GameDVR_Enabled -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "visual_effects": {
        "title": "Visual Effects (Performance)",
        "desc": "Disable animations for better FPS",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects' -EA SilentlyContinue).VisualFXSetting -eq 2",
        "apply": "New-Item -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects' -Name VisualFXSetting -Value 2 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects' -Name VisualFXSetting -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "background_apps": {
        "title": "Background Apps",
        "desc": "Block background apps from running",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications' -EA SilentlyContinue).GlobalUserDisabled -eq 1",
        "apply": "New-Item -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications' -Name GlobalUserDisabled -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications' -Name GlobalUserDisabled -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "delivery_opt_p2p": {
        "title": "Delivery Optimization P2P",
        "desc": "Stop Windows Update sharing to other PCs",
        "check": "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config' -EA SilentlyContinue).DODownloadMode -eq 0",
        "apply": "New-Item -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config' -Name DODownloadMode -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config' -Name DODownloadMode -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    "hibernation": {
        "title": "Hibernation File",
        "desc": "Remove hiberfil.sys (frees 8-16 GB)",
        "check": "-not (Test-Path 'C:\\hiberfil.sys')",
        "apply": "powercfg /h off;'ok'",
        "revert": "powercfg /h on;'ok'",
    },
    # ── Services ───────────────────────────────────────────────
    "xbox_services": {
        "title": "Xbox Services",
        "desc": "Disable Xbox gaming services",
        "check": "(Get-Service XblAuthManager -EA SilentlyContinue).StartType -eq 'Disabled' -and (Get-Service XblGameSave -EA SilentlyContinue).StartType -eq 'Disabled' -and (Get-Service XboxNetApiSvc -EA SilentlyContinue).StartType -eq 'Disabled' -and (Get-Service XboxGipSvc -EA SilentlyContinue).StartType -eq 'Disabled'",
        "apply": "foreach($s in 'XblAuthManager','XblGameSave','XboxNetApiSvc','XboxGipSvc'){Stop-Service $s -Force -EA SilentlyContinue; Set-Service $s -StartupType Disabled -EA SilentlyContinue};'ok'",
        "revert": "foreach($s in 'XblAuthManager','XblGameSave','XboxNetApiSvc','XboxGipSvc'){Set-Service $s -StartupType Automatic -EA SilentlyContinue; Start-Service $s -EA SilentlyContinue};'ok'",
    },
    "remote_registry": {
        "title": "Remote Registry",
        "desc": "Disable RemoteRegistry service",
        "check": "(Get-Service RemoteRegistry -EA SilentlyContinue).StartType -eq 'Disabled'",
        "apply": "Stop-Service RemoteRegistry -Force -EA SilentlyContinue; Set-Service RemoteRegistry -StartupType Disabled -EA SilentlyContinue;'ok'",
        "revert": "Set-Service RemoteRegistry -StartupType Manual -EA SilentlyContinue;'ok'",
    },
    "autoplay": {
        "title": "AutoPlay",
        "desc": "Disable AutoPlay for all drives",
        "check": "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\AutoplayHandlers' -EA SilentlyContinue).DisableAutoplay -eq 1",
        "apply": "New-Item -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\AutoplayHandlers' -Force -EA SilentlyContinue|Out-Null; Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\AutoplayHandlers' -Name DisableAutoplay -Value 1 -Type DWord -Force -EA SilentlyContinue;'ok'",
        "revert": "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\AutoplayHandlers' -Name DisableAutoplay -Value 0 -Type DWord -Force -EA SilentlyContinue;'ok'",
    },
    # ── Bloatware ──────────────────────────────────────────────
    "bloatware": {
        "title": "Bloatware Apps",
        "desc": "Remove News, Weather, Solitaire, etc.",
        "check": "(Get-AppxPackage -Name 'Microsoft.BingNews' -EA SilentlyContinue) -eq $null",
        "apply": "foreach($a in 'Microsoft.BingNews','Microsoft.BingWeather','Microsoft.GetHelp','Microsoft.Getstarted','Microsoft.MicrosoftSolitaireCollection','Microsoft.People','Microsoft.WindowsFeedbackHub','Microsoft.ZuneMusic','Microsoft.ZuneVideo','Microsoft.YourPhone','Clipchamp.Clipchamp'){Get-AppxPackage -Name $a -AllUsers -EA SilentlyContinue|Remove-AppxPackage -AllUsers -EA SilentlyContinue};'ok'",
        "revert": "foreach($a in 'Microsoft.BingNews','Microsoft.BingWeather','Microsoft.GetHelp','Microsoft.Getstarted','Microsoft.MicrosoftSolitaireCollection','Microsoft.People','Microsoft.WindowsFeedbackHub','Microsoft.ZuneMusic','Microsoft.ZuneVideo','Microsoft.YourPhone','Clipchamp.Clipchamp'){try{winget install --id $a --silent --accept-package-agreements --accept-source-agreements 2>$null|Out-Null}catch{}};'attempted'",
    },
}


# ------------------------------------------------------------------
#  BOOST MODE  — one-tap performance preset
# ------------------------------------------------------------------
BOOST_TWEAKS = [
    "game_dvr", "visual_effects", "background_apps",
    "telemetry_services", "telemetry_registry", "telemetry_tasks",
    "search_box", "taskview_btn", "chat_btn", "widgets",
    "bing_search", "copilot", "recall", "advertising_id",
    "xbox_services", "delivery_opt_p2p", "hibernation",
]


# ------------------------------------------------------------------
#  Version filtering
# ------------------------------------------------------------------
def applicable_tweaks(win11=None) -> dict:
    """Return tweaks that apply to this Windows version."""
    if win11 is None:
        win11 = is_win11()
    return {
        k: tw for k, tw in TWEAKS.items()
        if tw.get("requires") != "win11" or win11
    }


def applicable_boost(win11=None) -> list:
    """Return the boost tweak keys that apply to this Windows version."""
    applicable = applicable_tweaks(win11)
    return [k for k in BOOST_TWEAKS if k in applicable]
