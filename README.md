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
- ⭐ **More tab** — CPU benchmark, log viewer, settings, game detection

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

Plus: sparkline charts, system health score, theme switcher (Cyber / Matrix / Synthwave), system info strip.

### 🚀 Boost Mode

One tap — applies:

- Game DVR / Game Bar off
- Visual Effects off
- Background apps blocked
- Telemetry services + registry + scheduled tasks off
- Search box, Task View, Chat, Widgets hidden
- Bing search, Copilot, Recall, Advertising ID off
- Xbox services, Delivery Optimization P2P off
- Hibernation file removed
- High Performance power plan set

**Pinned** — these reapply at every logon via Windows Scheduled Task. Stays ON until you tap **Disable Boost**.

### 🧹 Debloat tweaks (27)

Taskbar · Telemetry · Privacy · Performance · Services · Windows 11 only · Bloatware

Every tweak has a **check** — the app reads the real Windows state so it never lies about what's on.

**Auto restore point** — the first time you change something, a restore point is created.

### 📜 Scripts (17)

Clean temp files · Clean Windows Update cache · Clear Delivery Optimization cache · Empty recycle bin · Clear DirectX shader cache · Flush DNS · Reset network stack · Disable HPET · High Performance power plan · SFC scan · DISM cleanup · DISM restore · Reset Windows Search Index · Disable/Enable IPv6 · Create restore point

Cleanup scripts report **"freed X MB"** after running.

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
4. Follow the phone steps below

### From source

```bash
git clone https://github.com/retronovaz420/hud-pc-booster.git
cd hud-pc-booster
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
Requires Python 3.10+ on Windows 10 or 11.

📱 How to open it on your phone — step by step
This is the part everyone asks about. Follow it exactly.

Step 1 — Start HUD on your PC
From release: double-click HUD.exe → click Yes on the UAC prompt

From source: run python main.py in PowerShell (with venv active)

The overlay appears top-left. A green dot appears in your system tray (bottom-right near the clock).

Do not close this — it must stay running while you use the phone.

Step 2 — Make sure phone and PC are on the same network
Pick one of these — all work:

Method	What you do
Wi-Fi (simplest)	PC and phone connect to the same Wi-Fi router
Ethernet + Wi-Fi	PC on Ethernet, phone on the same router's Wi-Fi — they can still reach each other
USB tethering (Android)	Plug phone into PC via USB → Settings → Network → Hotspot & Tethering → USB tethering ON
USB tethering (iPhone)	Plug phone into PC via USB → Settings → Personal Hotspot → ON → USB Only
Wi-Fi/Ethernet is simplest — if the PC and phone are on the same router, they can talk. USB tethering is the fallback for when you don't have Wi-Fi or want a direct connection.

Step 3 — Find your PC's IP address
On your PC, open PowerShell and run:

powershell
ipconfig | findstr /C:"IPv4"
You'll see something like:

text
   IPv4 Address. . . . . . . . . . . : 192.168.1.42
Copy that number — that's your PC's IP.

Which one do you pick? If multiple IPs show up:

Wi-Fi / Ethernet → typically 192.168.0.x or 192.168.1.x

Android USB tethering → 192.168.42.x

iPhone USB tethering → 172.20.10.x

Pick the one that matches how you connected

Step 4 — Open it on your phone
On your phone's browser (Chrome, Safari, Firefox — any works), type:

text
http://192.168.1.42:5000
Replace 192.168.1.42 with your PC's IP from Step 3.

You should now see the live dashboard — gauges updating every second, FPS, temps, everything.

Step 5 — Open the control page
From the dashboard, tap "GO TO CONTROL →" at the bottom — or go directly to:

text
http://192.168.1.42:5000/debloat
Step 6 — Enter the API token (first time only)
The first time you open /debloat, a prompt asks:

text
Enter API token:
Type:

text
Home-Pc
Press OK.

The phone saves it — you never type it again on this device.

Change the token? Edit core/config.py — find API_TOKEN = "Home-Pc" and change it. Then clear the phone's stored token (Chrome → Site settings → Storage → Clear).

Step 7 — Add it to your home screen (optional but nice)
Chrome on Android: tap the ⋮ menu → Add to Home Screen → Install

Safari on iPhone: tap the Share icon → Add to Home Screen

Now it opens like a real app from your home screen.

Step 8 — Done. Start boosting.
Boost tab → tap Enable Boost → applies 17 tweaks + power plan

Tweaks tab → toggle individual tweaks on/off

Scripts tab → run one-shot cleanups

System tab → control power, kill processes

More tab → benchmark, settings, log

🔥 Phone can't connect? (firewall fix)
Windows Firewall often blocks port 5000 the first time.

Fastest fix — on your PC, run this once in admin PowerShell (right-click Start → Terminal (Admin)):

powershell
New-NetFirewallRule -DisplayName "HUD Port 5000" -Direction Inbound -LocalPort 5000 -Protocol TCP -Action Allow
Then reload the phone browser.

Or — when Windows shows the popup "Allow Python to communicate on these networks" the first time you start HUD, tick both Private and Public → click Allow.

Still not working? Check these
Problem	Fix
Page won't load at all	Phone and PC on the same network? Try ping 192.168.1.42 from another device
"Site can't be reached"	Check the IP again — it may have changed if you rebooted. Run ipconfig again
Loads but "template not yet created"	The exe was built without HTML templates — use the latest release, or the source version
Token rejected	Clear phone browser storage (Chrome → Site settings → Storage → Clear) then reload and re-enter the token
USB tethering IP	Must use the tethering adapter's IP (192.168.42.x for Android, 172.20.10.x for iPhone) — not your normal Wi-Fi IP
Architecture
text
main.py              # Entry — starts everything
core/
  config.py          # Paths, API token, constants
  state.py           # Shared metrics + history
  log.py             # Log file redirect
  ps_runner.py       # PowerShell runner + restore point
  sensors.py         # GPU/CPU sensor reading
  collector.py       # 1 Hz metrics loop
  fps.py             # PresentMon wrapper
  overlay.py         # Desktop tkinter overlay
  tray.py            # System tray icon
  tweaks_data.py     # 27 Windows tweaks
  scripts_data.py    # 17 one-shot scripts
  sticky.py          # Pinned-tweak logon task
  features.py        # Sysinfo, benchmark, suspend, log, settings
web/
  api.py             # Flask routes
  templates/
    index.html       # Phone dashboard
    debloat.html     # Phone control page
Safety
Restore point created automatically before first change

Every tweak has a revert — flip it off, or hit Revert All

Every tweak has a check — reads real Windows state

Sticky pins — if you pin a tweak, it re-applies at logon via Scheduled Task. Remove the pin to stop

⚠️ Do not run this on a work or school PC. Debloat changes Windows settings.

License
MIT — see LICENSE.

Contributing
PRs welcome. Test on your own PC first, small focused changes, include what you tested in the PR description.

Status
✅ Dashboard, gauges, FPS, Boost, Tweaks, Scripts — stable

✅ Overlay, tray, settings, benchmark, suspend — stable

⚠️ Single-file exe has pythonnet DLL issues — use onedir folder build for now

🔜 GitHub Actions auto-build on push

🔜 HudOS Linux distro (fork of Bazzite with HUD as the shell)

text

4. Scroll down → click **Commit changes**

---

**Reply with:**
1. Did the paste + commit succeed?
2. On GitHub → scroll down — does the **"How to open it on your phone — step by step"** section show with all 8 steps?
3. Does the **firewall fix** table show at the bottom?
