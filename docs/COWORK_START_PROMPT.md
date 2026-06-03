---
tags: [meta, agents, prompt]
---

# Backfill Start Prompt — Copy-Paste at the start of a chat-based agent session

> Use this with any chat-based agent that doesn't have a trace hook (OpenAI Codex CLI, GitHub Copilot, a web chat assistant, etc.). Paste the block below as the **first message** of a new session. The agent will backfill traces for any past sessions not yet in `05_Agents/Traces/`, and write its own trace into the same folder at the end.

---

## 📋 Stock prompt — PASTE THIS

```
Before any task, do the following:

1. List your available past sessions (use whatever session-history tool or
   export your agent provides; limit ~50).
2. For each session, check whether a trace file already exists in
   05_Agents/Traces/backfill/ in this vault with `_<session_id_short>_`
   in its name.
3. For every session without a trace file:
   - Read the session transcript (a short summary is enough).
   - Generate a .md file following the pattern of the existing backfill traces
     (frontmatter: tags, source: backfill, date, session, project, status).
   - Auto-detect the project from the content by matching against the
     project folder names in 01_Projects/ in this vault.
4. Report how many new traces you added.

Then start my main task below. When the task is finished, write your own
trace into the same folder following the same pattern.

---

MY TASK:
[<<< write what you actually want the agent to do here >>>]
```

---

## 🎯 Why this works

- **Every new session** first scans past sessions via your agent's session-history tool
- **Every new session** writes its own record at the end
- **No hooks, no git, no scheduled task** — just one paste at the start
- **Incremental** — the agent checks existing files and adds only new ones

## 🔄 If you forget to paste it

No problem. The next time you remember, paste the prompt into a new session and the agent catches up on everything missing.

## 📂 Output

All backfilled traces end up in:
```
05_Agents/Traces/backfill/
```

Any agent working in your Vault (Claude Code, Codex, Copilot, or custom) can read these files:
- `Glob "05_Agents/Traces/**/*.md"`
- `Grep "<ProjectName>" 05_Agents/Traces/` to filter by project
- Or an Obsidian Dataview query in `HOME.md`

That's all you need for a trace-driven workflow.
