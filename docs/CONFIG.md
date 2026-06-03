---
tags: [meta, config, setup]
---

# 🛠️ CONFIG — Production-Ready Checklist

> Everything you need to do to make the Vault fully operational. Time investment: ~10 minutes.

## ✅ Status overview

| Item | Status | Action |
|------|--------|--------|
| 📁 PARA structure | ✅ done | — |
| 📋 Templates | ✅ done | — |
| 🤖 Agent layer (`05_Agents/`) | ✅ done | — |
| 🔌 Dataview plugin | ⚠️ todo | See "Plugins" below |
| 🔌 Templater plugin | ⚠️ todo | See "Plugins" |
| 🔗 Agent trace hook | ⚠️ todo | See `_attachments/agent-setup/INSTALL.md` |
| 🤖 Agent skill | ⚠️ todo | See "Skill" below |
| 💾 Git backup | ⚠️ todo | See "Backup" below |
| 🔄 Cloud sync | optional | See "Sync" below |

## 🔌 Plugins (5 minutes)

### Essential (required for HOME, projects, and dynamic indexes to work)

1. **Dataview** — `Settings → Community plugins → Browse → "Dataview"` → Install → Enable
   - Without it, the dynamic tables in `HOME.md`, project indexes, and any generated index won't render

2. **Templater** — more powerful templates than the built-in Templates plugin
   - `Settings → Community plugins → Browse → "Templater"`
   - Set: Template folder = `99_Templates`

### Strongly recommended

3. **Tasks** — for `- [ ]` task management with due dates
4. **Calendar** — a calendar view; click a day = daily note
5. **Periodic Notes** — weekly, monthly, yearly notes

### For agents (later)

6. **Local REST API** — lets agents write to the Vault over HTTP (an alternative to direct filesystem access)
7. **Smart Connections** — semantic search with local embeddings

## 🤖 Skill — Vault agent skill (3 minutes)

There is an agent skill at `_attachments/skills/vault/SKILL.md` that explains the structure, conventions, and projects to your AI agent.

**How to install it for Claude Code:**

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills\vault"
Copy-Item "$HOME\Documents\MyVault\_attachments\skills\vault\SKILL.md" `
          "$HOME\.claude\skills\vault\SKILL.md"
```

```bash
# macOS / Linux
mkdir -p "$HOME/.claude/skills/vault"
cp "$HOME/Documents/MyVault/_attachments/skills/vault/SKILL.md" \
   "$HOME/.claude/skills/vault/SKILL.md"
```

After that, in Claude Code (CLI or editor extension):
```
> /skills
```
This shows the list and `vault` should be there. Activate it with:
```
> use the vault skill
```
or Claude Code will activate it automatically when it detects work inside your vault folder.

> Codex CLI and GitHub Copilot don't use the same skill mechanism — for those agents, point them at `_attachments/skills/vault/SKILL.md` (or `AGENT_INSTRUCTIONS.md`) directly in your prompt.

## 🔗 Agent trace hook (30 seconds)

See `_attachments/agent-setup/INSTALL.md`. In short, for Claude Code:

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "$HOME\.claude\hooks"
Copy-Item "$HOME\Documents\MyVault\_attachments\agent-setup\hooks\write-trace.js" `
          "$HOME\.claude\hooks\write-trace.js"
```

```bash
# macOS / Linux
mkdir -p "$HOME/.claude/hooks"
cp "$HOME/Documents/MyVault/_attachments/agent-setup/hooks/write-trace.js" \
   "$HOME/.claude/hooks/write-trace.js"
```

Then MERGE `_attachments/agent-setup/settings.json` into `~/.claude/settings.json` (CAUTION: don't overwrite — just add the `hooks` section, see INSTALL.md).

> Agents without a hook mechanism (Codex CLI, Copilot, or any chat-based agent) write traces manually — see `AGENT_INSTRUCTIONS.md` and `COWORK_START_PROMPT.md`.

## 💾 Backup — Git (5 minutes)

`.gitignore` is already set up. Initialize:

```bash
cd ~/Documents/MyVault        # Windows: cd %USERPROFILE%\Documents\MyVault
git init
git config user.email "you@example.com"
git config user.name "Your Name"
git add .
git commit -m "Initial vault: PARA + agent layer"
```

### Remote backup (recommended)

Create a **private** GitHub repo `MyVault` (or Gitea/GitLab) and:

```bash
git remote add origin git@github.com:<your-user>/MyVault.git
git branch -M main
git push -u origin main
```

### Automatic commit & push

The Obsidian **Obsidian Git** community plugin:
- `Settings → Community plugins → Browse → "Obsidian Git"` → Install → Enable
- `Settings → Obsidian Git`:
  - Vacuum: ON
  - Auto backup: 30 min
  - Auto pull: 10 min
  - Sync mode: rebase

This commits + pushes automatically every 30 minutes.

## 🔄 Cloud sync — Multi-device

**A self-hosted architecture: Syncthing + a mesh VPN + a nightly git push.**

See [[SYNC]] for the full setup guide. TL;DR:

- **Syncthing** (free, P2P encrypted) — sync between desktop, an always-on server, and your phone
- **A mesh VPN** (e.g. ZeroTier or Tailscale, free) — your phone reaches the server even away from home
- **Nightly git push** (a scheduled task on the server) — backup to a private GitHub repo, no commit spam

Files: `_attachments/sync-setup/.stignore` + `_attachments/sync-setup/nightly-git-backup.ps1`

## ⌨️ Hotkeys (cheat sheet)

| Action | Hotkey |
|--------|--------|
| Quick switcher | `Ctrl+O` |
| Command palette | `Ctrl+P` |
| Global search | `Ctrl+Shift+F` |
| Toggle edit/preview | `Ctrl+E` |
| New note | `Ctrl+N` |
| Open today's daily note | `Ctrl+Shift+D` |
| Graph view | (assign in settings) |
| Bookmarks | (assign) |
| Quick add task | (after the Tasks plugin) |

## 🧹 Maintenance

### Weekly (15 min, Sunday evening)

1. Empty `00_Inbox` — sort everything
2. Update `01_Projects/*/index.md` — which checkboxes are done?
3. Update `02_Areas/` — how are you doing against your standards?
4. Quick scan of `05_Agents/Traces/` for the past week — what did you delegate?
5. Git commit (`git status`, `git add .`, `git commit -m "weekly: <date>"`)

### Monthly (30 min)

1. Review `04_Archive/` — does anything belong back in active?
2. Re-tag any "general" notes — find the gold nuggets and move them into relevant projects
3. Prune `_attachments/` — large files no longer in use

## 🆘 Recovery

If the Vault breaks:

1. **Most recent commit:** `git checkout HEAD .`
2. **A specific past file:** `git log -- path/to/file.md` → find the commit hash → `git show <hash>:path/to/file.md`
3. **Reset the entire vault:** `git reset --hard <commit-hash>`
4. **Obsidian won't open the Vault at all:** move `.obsidian/workspace.json` out of the way (corrupted), Obsidian regenerates it

## 📌 Final files reference

| File | Purpose |
|------|-------|
| [[HOME]] | Dashboard |
| [[START_HERE]] | Onboarding & handbook |
| [[AGENT_INSTRUCTIONS]] | Trace protocol |
| `_attachments/agent-setup/INSTALL.md` | Agent trace hook setup |
| `_attachments/skills/vault/SKILL.md` | Agent skill |
