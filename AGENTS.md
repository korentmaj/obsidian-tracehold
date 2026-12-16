# This Vault — Agent Orientation

> Read this first. Treat it as your persistent memory.
>
> This file is for agents that read `AGENTS.md` (OpenAI Codex, GitHub Copilot agent).
> It mirrors `CLAUDE.md` (which Claude Code reads). Keep the two in sync.

This is a PARA-structured Obsidian vault with a built-in agent layer. Every project has its own
`CLAUDE.md` with goals, roadmap, and current state. Agents read these before doing work — no need
to ask the user for context.

## Persistent memory protocol (4 steps)

When working on anything:
1. **Read** root `CLAUDE.md` / `AGENTS.md` (this file).
2. **If project work** → read `01_Projects/<Project>/CLAUDE.md` + check the last 1–3 traces in
   `05_Agents/Traces/` for that project.
3. **Do the work.**
4. **Persist**: append decisions to the project `CLAUDE.md`, then write a fresh trace
   `YYYY-MM-DD_<short-id>_<slug>.md` to `05_Agents/Traces/`.

> **Claude Code** and **Codex** write that trace automatically (via hooks). **Copilot** and other
> chat agents must write the trace themselves at the end of the task — see frontmatter below.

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

## Trace frontmatter

```yaml
---
tags: [agent-trace, <claude-code|codex|copilot>]
date: YYYY-MM-DD
agent: <claude-code|codex|copilot>
project: "[[01_Projects/X/index]]"   # omit if not project work
status: completed
---
```
