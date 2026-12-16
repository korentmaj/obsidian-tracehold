# This Vault — Agent Orientation

> Read this first. Treat it as your persistent memory.
>
> Claude Code reads this file. Codex and GitHub Copilot read `AGENTS.md`, which mirrors it —
> keep the two in sync when you change the protocol.

This is a PARA-structured Obsidian vault with a built-in agent layer. Every project has its own CLAUDE.md with goals, roadmap, and current state. Agents read these before doing work — no need to ask the user for context.

**Traces are written automatically:** Claude Code (via a `Stop`/`SessionEnd` hook) and Codex (via a `notify` hook) write a trace to `05_Agents/Traces/` at the end of each session. Copilot writes its own trace per the instructions in `.github/copilot-instructions.md`.

## Persistent memory protocol (4 steps)

When working on anything:
1. **Read** root CLAUDE.md (this file)
2. **If project work** → read `01_Projects/<Project>/CLAUDE.md` + check last 1-3 traces in `05_Agents/Traces/` for this project
3. **Do the work**
4. **Persist**: append decisions to project CLAUDE.md, write fresh trace `YYYY-MM-DD_HHMM_<slug>.md` to `05_Agents/Traces/`

## Folder map

- `00_Inbox/` — unsorted, sort weekly
- `01_Projects/` — active projects, each has `CLAUDE.md` (agent brief) + `index.md` (Obsidian view)
- `02_Areas/` — ongoing areas
- `03_Resources/` — reference (People, Ideas)
- `04_Archive/` — done
- `05_Agents/Traces/` — past agent work (search here!)
- `06_Daily/` — daily notes
- `07_Meetings/` — meeting notes
- `08_Knowledge/MOCs/` — cluster-level briefs (cross-project context)
- `99_Templates/` — templates
- `_attachments/` — scripts, hooks, skills

## Where context lives

- **Current state across projects:** `STATE.md` (root)
- **Cross-project patterns:** `08_Knowledge/MOCs/<Cluster>_CLAUDE.md`
- **Search (if the `agent-vault` MCP server is connected):** `search_vault`, `read_note`, `recent_traces`
- **ChatGPT history:** `08_Knowledge/chatgpt/<Project>/` (if imported)

## Trace naming

`05_Agents/Traces/YYYY-MM-DD_HHMM_<slug>.md`

Frontmatter:
```yaml
tags: [agent-trace, claude-code]
date: YYYY-MM-DD
project: "[[01_Projects/X/index]]"
status: completed
```

