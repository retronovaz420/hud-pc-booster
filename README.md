cd C:\Users\retro\hud-pc-booster
@'
# HUD — Phone-Controlled PC Booster

> **Control your gaming PC from your phone.** Live gauges, one-tap Boost, debloat tweaks, real FPS — all over your local network. No cloud, no accounts, no telemetry.

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-active-brightgreen)

---

## What it does

Your PC runs a tiny background app. Your phone opens it as a web page. That's it.

**On the phone you get:**

- 📊 **Live gauges** — CPU, GPU, RAM, VRAM, temps, fan RPM, GPU clock, GPU power, network speed, disk speed, battery, uptime
- ⚡ **FPS counter** — real frame time via Intel PresentMon (not the fake Task Manager number)
- 🚀 **Boost Mode** — one tap applies 17 performance tweaks + High Performance power plan + pins them across reboots
- 🧹 **Debloat** — 27 Windows tweaks with per-item rollback and restore points
- 📜 **Scripts** — clean temp, flush DNS, clear shader cache, SFC scan, create restore point, and more
- ⚙️ **System control** — shutdown, restart, sleep, lock, kill processes, suspend processes
- 🔧 **More tab** — CPU benchmark, log viewer, settings, game detection

**On your PC you get:**

- A tiny click-through desktop overlay (3 icon-gauges that fill from bottom based on usage)
- A system tray icon (Show / Hide / Unlock for dragging / Quit)
- **~1% CPU usage, 0% GPU** — because it only reads sensors once a second

---

## Why this exists

Every gaming PC has the same problems:

- Task Manager is useless for GPU metrics
- Debloat scripts are one-way doors
- FPS overlays tank performance
- No way to check your PC while in a game

HUD fixes all four — **and puts the controls on your phone** so you never alt-tab out of CS2.

---

## Features in detail

### 📊 Phone dashboard (`/`)

Live metrics pulled every second:

| Metric | Source |
| :--- | :--- |
| CPU / RAM / network / disk | `psutil` |
| GPU usage / temps / fan / VRAM / clock / power | LibreHardwareMonitor (AMD-friendly sensor matching) |
| FPS | Intel PresentMon (`--v1_metrics` mode) |

Plus: 3 sparkline charts, system health score, theme switcher (Cyber / Matrix / Synthwave), system info strip.

### 🚀 Boost Mode

One tap — applies:
- Game DVR / Game Bar off
- Visual Effects off
- Background apps blocked
- Telemetry services + registry + tasks off
- Search box, Task View, Chat, Widgets hidden
- Bing search, Copilot, Recall, Advertising ID off
- Xbox services, Delivery Optimization P2P off
- Hibernation file removed
- High Performance power plan set

**Pinned** — these reapply at every logon via Windows Scheduled Task. Stays ON until you tap **Disable Boost**.

### 🧹 Debloat tweaks

27 tweaks across categories:
- Taskbar (search box, left-align, Task View, Chat, Widgets)
- Telemetry (services, registry, scheduled tasks)
- Privacy (activity history, tailored experiences, feedback, location, error reporting)
- Performance (Game DVR, visual effects, background apps, Delivery Optimization P2P, hibernation)
- Services (Xbox, Remote Registry, AutoPlay)
- Windows 11 only (Copilot, Recall)

Every tweak has a **check** — the app reads the real Windows state so it never lies about what's on.

**Auto restore point** — the first time you change something, a restore point is created. Configurable threshold per-tweak.

### 📜 Scripts

One-shot actions that report how much was freed:
- Clean temp files (frees MB)
- Clean Windows Update cache (frees GB)
- Clear Delivery Optimization cache
- Empty recycle bin
- Clear DirectX shader cache
- Flush DNS
- Reset network stack
- Disable HPET
- High Performance power plan
- SFC scan
- DISM component cleanup
- DISM RestoreHealth
- Reset Windows Search Index
- Disable / Enable IPv6
- Create restore point

### ⚙️ System tab

- **Power** — Shutdown / Restart / Sleep / Lock (with 30s countdown + cancel)
- **Processes** — Top 30 by CPU+mem, with Kill and Suspend buttons
- **Disk** — drive usage per partition
- **Network** — hostname + all IPv4 addresses
- **Startup** — all startup items (registry, folders, tasks)

### ⭐ More tab

- **CPU Benchmark** — 5-second stress test, 0-10000 score, saved best score
- **Settings** — temp alert thresholds, overlay position + opacity
- **Log viewer** — last 150 lines from `hud.log`
- **Game detection** — detects when a game is running, shows a BOOST banner

---

## Install

### From release (recommended)

Download the latest `HUD.exe` from [Releases](../../releases).

1. Double-click `HUD.exe`
2. Click **Yes** on the UAC prompt (needs admin for tweaks + power actions)
3. The overlay appears top-left — tray dot in the system tray
4. Open the URL shown in the terminal on your phone

### From source

---

## 📱 How to open it on your phone — step by step

This is the part everyone asks about. Follow it exactly.

### Step 1 — Start HUD on your PC

- **From release:** double-click `HUD.exe` → click **Yes** on the UAC prompt
- **From source:** run `python main.py` in PowerShell (with venv active)

The overlay appears top-left. A **green dot appears in your system tray** (bottom-right near the clock).

**Do not close this** — it must stay running while you use the phone.

### Step 2 — Make sure phone and PC are on the same network

Pick **one** of these — all work:

| Method | What you do |
| :--- | :--- |
| **Wi-Fi** (simplest) | PC and phone connect to the same Wi-Fi router |
| **Ethernet + Wi-Fi** | PC on Ethernet, phone on the same router's Wi-Fi — they can still reach each other |
| **USB tethering (Android)** | Plug phone into PC via USB → **Settings → Network → Hotspot & Tethering → USB tethering** ON |
| **USB tethering (iPhone)** | Plug phone into PC via USB → **Settings → Personal Hotspot → ON → USB Only** |

**Wi-Fi/Ethernet is simplest** — if the PC and phone are on the same router, they can talk. USB tethering is the fallback for when you don't have Wi-Fi or want a direct connection.

### Step 3 — Find your PC's IP address

On your **PC**, open PowerShell and run:

```powershell
ipconfig | findstr /C:"IPv4"    

```bash
git clone https://github.com/retronovaz420/hud-pc-booster.git
cd hud-pc-booster
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
