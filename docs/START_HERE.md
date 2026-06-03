---
tags: [meta, home]
---

# 👋 Welcome to your Vault

This is your **second brain**. Everything in one place: notes, projects, knowledge, and agent runs.

---

## 🚀 First steps (5 minutes)

1. **Open this Vault in Obsidian:**
   - Open the Obsidian app
   - Click "Open folder as vault"
   - Select your vault folder:
     - macOS / Linux: `~/Documents/MyVault`
     - Windows: `%USERPROFILE%\Documents\MyVault`
   - Click "Trust author and enable plugins"

2. **Check that everything is in place** — in the left panel (file explorer) you should see all folders from `00_Inbox` to `99_Templates`.

3. **Create your first daily note:**
   - Press `Ctrl+Shift+D` (or click the calendar icon on the left)
   - A file like `06_Daily/2026-01-01.md` is created automatically from the template

4. **Read the structure explanation below.**

---

## 🗂️ Structure (PARA + Agents)

| Folder | What goes in |
|------|---------------|
| `00_Inbox` | Everything new. Sort it later. |
| `01_Projects` | Things with a deadline and a goal. |
| `02_Areas` | Ongoing responsibilities (health, finance, career). |
| `03_Resources` | References, articles, materials by topic. |
| `04_Archive` | Done and abandoned. |
| `05_Agents` | Everything AI agents do for you (traces, outputs, prompts). |
| `06_Daily` | Daily notes (1 file/day). |
| `07_Meetings` | Meetings (1 file/meeting). |
| `08_Knowledge` | Your own Zettelkasten notes. |
| `99_Templates` | Templates for everything above. |
| `_attachments` | Images, PDFs, all attachments. |

**The PARA rule:** if you're not sure where something belongs — drop it in `00_Inbox` and sort it during your weekly review.

Each folder has a `README.md` explaining it — read them as you go.

---

## 🤖 How agents write to the Vault

Every AI agent that works for you — Claude Code, OpenAI Codex CLI, or GitHub Copilot — should follow this protocol:

1. **Before work:** create a new file in `05_Agents/Traces/` named `YYYY-MM-DD_<sessionid-short>_<slug>.md`, using the template `99_Templates/agent-trace-template.md`.
2. **During work:** log the steps into that trace file.
3. **After work:** the final output goes into `05_Agents/Outputs/`, linked from the trace and from the related project.
4. **Every trace links back:** `[[01_Projects/ProjectName/index]]` — so all agent runs show up automatically on the project (via a Dataview query in the project template).

Next time you ask an agent to "do X for project Y", you can paste this protocol or just reference it: *"Follow the agent protocol in START_HERE.md."*

---

## 🔌 Recommended plugins

### Built-in (already enabled)

- **Daily Notes** — `Ctrl+Shift+D` for today's note
- **Templates** — insert a template with `Ctrl+T`
- **Graph view** — a visual graph of all your links
- **Backlinks** — see what links to a note
- **Canvas** — an infinite whiteboard for brainstorming
- **Markdown Importer** — import from a Notion export

### Community plugins (recommended, install yourself)

Go to `Settings → Community plugins → Turn on community plugins → Browse`, and search for:

1. **Templater** — more powerful templates (date expressions, dynamic inserts)
2. **Dataview** — strongly recommended. Builds dynamic lists (e.g. "show me all active projects"). The project template already includes a Dataview query — it won't render without this plugin.
3. **Tasks** — to-do management with `- [ ] task 📅 2026-01-01` syntax
4. **Calendar** — a calendar view in the sidebar; click a day → daily note
5. **Periodic Notes** — weekly / monthly / yearly notes (alongside daily)
6. **Style Settings** — custom CSS knobs

### For agents / advanced (later)

7. **Local REST API** — lets agents write to the Vault over HTTP
8. **Smart Connections** — semantic search with embeddings
9. **Obsidian Git** — automatic git commit/push (backup + history)

---

## 📥 Import from Notion (when you're ready)

1. In Notion: `Settings → Settings → Export all workspace content → Markdown & CSV`
2. Unzip the export
3. In Obsidian: `Ctrl+P → Importer: Open importer → Notion (.zip)` (requires the Importer plugin, which you can enable from core plugins or install as the community `Importer` plugin)
4. Target folder: `00_Inbox/notion-import` (then sort)

---

## 📱 Other notes & paper

- Many note apps don't have a good export. The simplest path: take screenshots or copy-paste into the Vault. Going forward, consider writing directly in the Obsidian mobile app.
- Paper notes: photo → `_attachments/`, transcription → `00_Inbox/` (you can ask your AI agent for OCR if you add the image).

---

## 🗓️ Weekly routine (recommended)

**Sunday evening, 15 minutes:**
1. Empty `00_Inbox` — sort every item
2. Review `01_Projects` — what's stuck, what's done?
3. Review `02_Areas` — how are you doing against your standards?
4. Quick scan of `05_Agents/Traces` for the past week — what did you delegate, what worked?

---

## 🆘 Help

If something is confusing:
- Read the README in the relevant folder
- Ask your AI agent in chat — you can look at it together and fix whatever is awkward
- Obsidian docs: https://help.obsidian.md

---

**Last updated:** 2026-01-01
**Version:** v1.0 (initial setup)
