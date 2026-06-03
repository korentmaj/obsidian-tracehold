---
tags: [meta, sync, mobile, setup]
---

# 📱 SYNC — Your Vault on every device

> Goal: your Vault available on a desktop + an always-on server + a phone, **no SaaS, no commit spam, P2P encrypted**. **The phone gets only a lean subset** (a few KB, not gigabytes).

## 🏗️ Architecture

```
┌──────────────────┐         ┌──────────────────┐
│   Desktop        │◀───────▶│  Server          │     FULL sync:
│  Your main       │  FULL   │  Always-on hub   │     all folders
│  work machine    │         │  Backup target   │     (.stignore-desktop)
└──────────────────┘         └─────────┬────────┘
         ▲                              │
         │      Mesh VPN                │
         └──────────────┬───────────────┘
                        ▼
              ┌──────────────────┐
              │   Phone          │     LEAN subset:
              │   Obsidian app   │     project indexes,
              │   + Syncthing    │     todos, daily notes,
              │   lean only      │     ideas, MOCs
              └──────────────────┘     (.stignore-mobile)
```

**What goes where:**

| Device | Sync content | Size |
|---------|--------------|------|
| **Desktop + server** | FULL vault (all projects, knowledge, archive) | large |
| **Phone** | Project indexes, Inbox (quick notes), Daily notes, Ideas, MOCs, templates | small |

Phone excludes: `04_Archive`, large knowledge dumps under `08_Knowledge`, and `_attachments` (scripts + binaries). The server keeps the full backup; the phone keeps a lean working set.

**Components:**
- **Syncthing** (P2P sync) → real-time replication with per-device ignore patterns
- **Mesh VPN** (e.g. ZeroTier or Tailscale) → the phone reaches the server like it's "home" even on mobile data
- **Nightly git push** (a scheduled task on the server) → backup to a private GitHub repo
- **Obsidian mobile app** → opens the lean Syncthing folder as a Vault

**Why this stack:**
- $0 recurring (Obsidian Sync is a paid subscription)
- Your data never goes to a third-party cloud
- Offline-first (the phone works without the VPN; sync just waits)
- No commit spam (the git push is a nightly automated job)
- Phone storage stays small

---

## 0️⃣ One-command initial setup (git + GitHub + nightly task)

**Run the one-click setup first:**

```powershell
# Windows, PowerShell as Administrator
cd $HOME\Documents\MyVault\_attachments\sync-setup
.\setup-all.ps1
```

The script does:
1. `git init` in your vault
2. `gh repo create MyVault --private` (uses your `gh` CLI auth)
3. Push to a private GitHub repo
4. Registers a scheduled task for the nightly auto-backup (3:00 AM)

**Everything in about 30s, and idempotent (safe to run multiple times).**

Then continue with the Syncthing steps below.

---

## 1️⃣ Syncthing setup

### Step 1: Install on the desktop

Download [Syncthing for Windows](https://syncthing.net/downloads/) — **SyncTrayzor** offers a simpler UX. (On macOS/Linux, install Syncthing from your package manager.)

After installation the Web UI opens at `http://localhost:8384`.

**Add a folder:**
1. "Add Folder" → Folder ID: `myvault` → Folder Path:
   - Windows: `%USERPROFILE%\Documents\MyVault`
   - macOS / Linux: `~/Documents/MyVault`
2. Folder Type: **Send & Receive**
3. Ignore Patterns tab: paste the contents of `_attachments/sync-setup/.stignore-desktop`

### Step 2: Install on the server

Same procedure. The folder path can be anywhere on the server (e.g. `D:\sync\MyVault` or `/srv/sync/MyVault`).

**Pair the devices:**
1. On the desktop open `http://localhost:8384` → click "Add Remote Device"
2. Grab the Device ID from the server (open the server's Syncthing UI → copy the Device ID from the Actions menu)
3. Paste it on the desktop, accept on both sides
4. Share the `myvault` folder with the server

After 1-2 minutes sync begins.

### Step 3: Install on the phone (LEAN subset!)

[Syncthing-Fork for Android](https://play.google.com/store/apps/details?id=com.github.catfriend1.syncthingandroid) (the Fork build tends to be updated more regularly).

**Setup:**
1. Grant the app storage permissions
2. Pair with the desktop (or server) — scan the QR code (Syncthing desktop UI → Actions → Show ID → QR)
3. Accept the share from the desktop for the `myvault` folder
4. Folder path on the phone: `/storage/emulated/0/MyVault` (or anywhere on internal storage)
5. Folder Type: **Send & Receive**
6. **IMPORTANT: Ignore Patterns** → paste the contents of `_attachments/sync-setup/.stignore-mobile`
   - This way the phone gets only: project indexes, Inbox, Daily, Ideas, MOCs, People — just a few KB
   - It does **not** get: Archive, large knowledge dumps, or `_attachments` (scripts + binaries)

**Also:**
- "Run On Wi-Fi Only" → ON, "Run On Mobile Data" → OFF (for data savings; the mesh VPN still works over mobile, you just disable background sync)
- "Run When Device Idle" → ON (sync while charging and idle)

---

## 2️⃣ Mesh VPN (access away from home)

Use a free mesh VPN such as ZeroTier or Tailscale so the phone can reach the server from anywhere:

1. **Server and desktop on the same VPN network** → both have a VPN IP
2. **Add the phone to the same network** → install the VPN app on Android
3. Authorize the phone in the VPN admin panel

After this the phone still reaches the server over mobile data via its VPN IP. Syncthing finds the server automatically (auto-discovery over the VPN).

---

## 3️⃣ Obsidian on the phone

1. Install **Obsidian** from the app store
2. On first launch → "Open folder as vault" → select `/storage/emulated/0/MyVault` (where you set the Syncthing folder)
3. Trust author and enable plugins

**Important:**
- Mobile Obsidian doesn't have every community plugin, but Dataview works
- Templater works
- Avoid running heavy sync ops on the phone (battery)

---

## 4️⃣ Nightly git backup (scheduled task)

Run a cron-like task on the always-on server. Every night at 3:00 it commits + pushes to a private GitHub repo. **Zero manual work.**

### Setup

```bash
# 1. git init in your vault (on the server or desktop)
cd /srv/sync/MyVault          # wherever your copy lives
git init
git config user.email "you@example.com"
git config user.name "Your Name"
git add .
git commit -m "Initial commit"

# 2. Create a private GitHub repo (on github.com)
# 3. Connect it
git remote add origin git@github.com:<your-user>/MyVault.git
git branch -M main
git push -u origin main
```

### Nightly script

See `_attachments/sync-setup/nightly-git-backup.ps1` — a ready-made script.

**Register the scheduled task (Windows):**

```powershell
# On the server, PowerShell as Admin:
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
  -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$HOME\Documents\MyVault\_attachments\sync-setup\nightly-git-backup.ps1`""

$trigger = New-ScheduledTaskTrigger -Daily -At 3:00am

Register-ScheduledTask -TaskName "MyVault Nightly Git Backup" `
  -Action $action -Trigger $trigger -RunLevel Highest -User $env:USERNAME
```

On macOS / Linux, use `cron` instead:
```bash
# crontab -e, then add:
0 3 * * * cd ~/Documents/MyVault && git add . && git diff --cached --quiet || git commit -m "auto: $(date +\%F)" && git push
```

Each night it:
1. `git add .`
2. If there are changes → `git commit -m "auto: YYYY-MM-DD"` → `git push`
3. If there are no changes → no-op, logs "no changes"

**No intervention from you. The GitHub commit history is your version-control safety net.**

---

## 5️⃣ Important excludes

See `_attachments/sync-setup/.stignore` — this content goes into Syncthing **Ignore Patterns** for each device. It excludes:

- `.obsidian/workspace.json` (per-device, otherwise it conflicts)
- `.obsidian/cache/` (regenerable)
- `*.tmp`, `*.swp`
- Large binary blobs

`.gitignore` in the Vault root covers the git side.

---

## ✅ Quick test workflow

1. On the desktop: create a new file `00_Inbox/test.md`
2. Within ~5s it appears on the server (check the folder on the server)
3. Within ~5s it appears on the phone (the Obsidian app shows the new note)
4. Later that night at 3:00 = git commit + push to GitHub

If any step fails, follow the diagnostics below.

---

## 🩺 Troubleshooting

| Problem | Fix |
|---------|---------|
| Sync doesn't happen | Make sure all devices are in the same Syncthing network, accept the remote device |
| Phone can't find the server | Same VPN network? Check the phone has a VPN IP |
| Obsidian won't open the Vault | Grant the app storage permission; restart the app |
| Git push fails (credentials) | Set up an SSH key on the server: `ssh-keygen`, add `cat ~/.ssh/id_ed25519.pub` to GitHub |
| Conflict on `.obsidian/workspace.json` | Add `*.workspace.json` to `.stignore` |
| Battery drain | Set Android Syncthing "Run conditions" → Wi-Fi only, charging only |

---

## 🔐 Security tips

- **Syncthing:** every connection is TLS-encrypted, not a concern
- **Mesh VPN:** the network is yours, you approve devices manually
- **GitHub repo:** strictly **private**. A public repo would expose everything inside.
- **Server:** don't expose the Syncthing UI ports to the internet. Access it only over the VPN or at home.

---

## 💰 Total cost

| Component | Monthly |
|------------|---------|
| Syncthing | $0 |
| Mesh VPN (free tier) | $0 |
| GitHub private repo | $0 |
| Your server (electricity) | already running |

**Total: $0/mo.**

Compared to paid alternatives (managed sync services, cloud storage subscriptions), this self-hosted stack costs nothing recurring.
