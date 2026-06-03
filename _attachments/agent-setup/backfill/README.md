---
tags: [meta, backfill, agent-traces]
---

# Backfill: Past Sessions → Traces

Generate traces from the **entire history** of your AI conversations.

## Cowork past sessions

Done automatically inside a Cowork session. See `05_Agents/Traces/cowork-backfill/`.

## Claude Code (CLI + VS Code extension)

Script: `cc-backfill.py` in this folder.

Reads `~/.claude/projects/*/[uuid].jsonl` (all past sessions), parses the
transcripts, and generates **one trace .md per session**.

### How to run

```powershell
# On your Windows PC:
cd $HOME\Documents\MyVault\_attachments\agent-setup\backfill
# Optional: point at a non-default vault location
$env:VAULT_PATH = "$HOME\Documents\MyVault"
python cc-backfill.py
```

The script:
- Scans `~/.claude/projects/` (all past Claude Code sessions)
- Each `.jsonl` transcript = 1 trace file in `<vault>/05_Agents/Traces/cc-backfill/`
- Auto-detects the project by scanning your `01_Projects/*/` folder names
  and matching them against the working directory and session content
- Frontmatter: `cc-session ID, date, model, tool calls, project link`

Cost: **$0** (runs locally, no API calls).

### After setup

All **future** Claude Code sessions are written to `05_Agents/Traces/`
automatically via the `write-trace.js` hook
(see `_attachments/agent-setup/claude-code/INSTALL.md`).

## Claude.ai web chat

**No API hook** — Claude.ai is a web app, so there is no access to your past
conversations.

### Manual export

1. Go to **claude.ai/settings/privacy → Export data**
2. Anthropic emails you a ZIP (within 7 days)
3. Unpack it somewhere, e.g. `$HOME\Desktop\claudeai-export\`
4. Point the importer at it (same approach as the ChatGPT importer):
   - Parse messages
   - Score, detect project
   - Top 10% Tier A → Knowledge, the rest → Archive stubs
   - INDEX.md

The `conversations.json` format differs from ChatGPT's, but the pipeline is
the same.

## Final folder layout

```
05_Agents/Traces/
├── README.md
├── (current session traces, auto)
├── cowork-backfill/         (Cowork sessions)
├── cc-backfill/             (from cc-backfill.py)
└── claude-ai-backfill/      (from claude.ai export pipeline)
```

Everything is searchable in Obsidian and linked to projects (auto-detected).
