# Copilot instructions — Obsidian Tracehold

> This file is auto-loaded by GitHub Copilot (Chat & agent mode in VS Code) when this folder
> is open. It makes Copilot follow the same persistent-memory protocol as Claude Code and Codex.
> It is copied to `<vault>/.github/copilot-instructions.md` by the installer.

You are working inside a **PARA-structured Obsidian vault with an AI agent memory layer**.
Treat the vault as your persistent memory. Before doing anything, orient yourself from it.

## Persistent memory protocol (follow every task)

1. **Read** the vault root `CLAUDE.md` (a.k.a. `AGENTS.md`) for orientation.
2. **If the work concerns a project** → read `01_Projects/<Project>/CLAUDE.md`, and skim the
   most recent 1–3 trace files in `05_Agents/Traces/` that mention that project.
3. **Do the work.**
4. **Persist:**
   - Append key decisions / status changes to `01_Projects/<Project>/CLAUDE.md`.
   - Write a fresh trace to `05_Agents/Traces/` (see below). Copilot has no automatic
     end-of-session hook, so **you must write the trace yourself** at the end of the task.

## Writing a trace (do this at the end of each task)

Create `05_Agents/Traces/<YYYY-MM-DD>_<short-id>_<slug>.md` where `<slug>` is a short
kebab-case description and `<short-id>` is any short unique token. Use this frontmatter:

```yaml
---
tags: [agent-trace, copilot]
date: YYYY-MM-DD
agent: copilot
project: "[[01_Projects/<Project>/index]]"   # omit if not project work
status: completed
---
```

Then a short body: the prompt, what you did, files changed, and any follow-ups. Keep it concise.

## Conventions

- Use Obsidian wiki-links: `[[01_Projects/Acme-Website/index]]`.
- New notes go in the right PARA bucket (`00_Inbox/` if unsure); always add YAML frontmatter.
- Don't delete notes — move to `04_Archive/`.
- Never write secrets/API keys/passwords into notes — store a reference instead
  (e.g. "API key in 1Password → Acme"). A pre-commit secret scanner may block commits that contain them.
