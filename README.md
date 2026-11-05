<p align="center">
  <img src="assets/demo.gif" alt="Obsidian Tracehold demo" width="800" />
</p>

# Agent Vault

**A PARA-structured Obsidian vault that doubles as persistent memory for your AI coding agents.**

Every time Claude Code, OpenAI Codex, or GitHub Copilot does work for you, it (1) **orients itself**
from the vault before starting and (2) **leaves a trace** of what it did — automatically. Over time
the vault becomes a searchable, self-updating log of everything your agents have done, organized by
project, all stored as plain Markdown you fully own.

No servers, no SaaS, no recurring cost. Just Markdown files + a tiny local hook.

---

## Why

AI agents are stateless. Ask one to "do X for project Y" and it has no idea what the last three
sessions did. This vault fixes that with one simple convention:

> **Read the vault before working. Write a trace after working.**

Each agent reads its orientation file, checks recent traces for the project, does the work, then
records what happened. The next agent (any agent) picks up with full context.

```
You ──▶ Claude Code / Codex / Copilot ──▶ does work
                     │
                     ├─ before: reads CLAUDE.md / AGENTS.md + recent traces
                     └─ after:  writes 05_Agents/Traces/2026-06-03_a1b2_<slug>.md
```

## Quick start (≈2 minutes)

```bash
git clone <this-repo> agent-vault
cd agent-vault
```

**Windows (PowerShell):**
```powershell
./setup.ps1
```
**macOS / Linux:**
```bash
./setup.sh
```

The installer asks **where your vault should live** (use this folder, point at an existing vault, or
create a fresh one), then asks **which agents to wire up**, and does the rest. It is safe and
idempotent — it never overwrites your existing agent config without asking.

> Requires [Node.js](https://nodejs.org) (LTS). That's the only dependency for the trace hooks.

## What gets wired up

| Agent | Orientation (reads) | Traces (writes) | Mechanism |
|-------|--------------------|-----------------|-----------|
| **Claude Code** (CLI + IDE extension) | `CLAUDE.md` | automatic | `Stop`/`SessionEnd` hook → `write-trace.js` |
| **OpenAI Codex CLI** | `AGENTS.md` | automatic | `notify` hook → `codex-trace.js` |
| **GitHub Copilot** (VS Code) | `.github/copilot-instructions.md` + `AGENTS.md` | agent-written | instruction tells Copilot to write the trace |

All three resolve the vault from one central file, `~/.agent-vault/config.json`, so there are **no
hardcoded paths**. Move your vault later? Edit that one file.

## Structure (PARA + agent layer)

```
00_Inbox/         New stuff lands here, sort later
01_Projects/      Active projects — each has CLAUDE.md (agent brief) + index.md
02_Areas/         Ongoing responsibilities (no deadline)
03_Resources/     Topical references (Ideas, People)
04_Archive/       Done / dropped
05_Agents/        ← the agent layer
  Traces/         One .md per agent session (auto-written)
  Outputs/        Deliverables
  Prompts/        Reusable prompts
06_Daily/         Daily notes
07_Meetings/      Meeting notes
08_Knowledge/     Permanent notes + MOCs (cluster briefs)
99_Templates/     Templates for everything above
_attachments/     Scripts, hooks, skills
  agent-setup/    ← all the agent wiring (per-agent INSTALL guides)
  sync-setup/     Optional: git backup + secret scan + nightly push
CLAUDE.md         Root orientation (Claude Code)
AGENTS.md         Root orientation (Codex / Copilot) — mirrors CLAUDE.md
```

## How traces work

Each trace is a Markdown file with YAML frontmatter:

```yaml
---
tags: [agent-trace, claude-code]
date: 2026-06-03
agent: claude-code
model: claude-opus-4-8
project: "[[01_Projects/Acme-Website/index]]"
status: completed
---
```
…followed by the prompt, a summary of the result, and tool-call counts. The project link is
auto-detected when you run an agent from inside `01_Projects/<Project>/`. In Obsidian, every
project page can show its traces via a Dataview query.

The hooks are **$0** (they read local transcripts, no API calls), run in ~100ms, and are written to
**never block** your agent — if a hook errors, the agent continues normally.

## Optional extras

- **Backfill past sessions** → `_attachments/agent-setup/backfill/` imports your *existing* Claude
  Code / chat history into traces.
- **Git backup + secret scanning** → `_attachments/sync-setup/` adds a *best-effort* pre-commit
  secret scanner (Windows + macOS/Linux, bypassable with `--no-verify` — not a guarantee), a
  private-repo helper, and a nightly backup. See [`docs/SECURITY.md`](docs/SECURITY.md).
- **Multi-device sync** → [`docs/SYNC.md`](docs/SYNC.md) (Syncthing + mesh VPN, P2P, $0).
- **ChatGPT history import** → `_attachments/chatgpt-import/`.

## Docs

- [`docs/START_HERE.md`](docs/START_HERE.md) — open the vault and learn the structure
- [`docs/AGENT_INSTRUCTIONS.md`](docs/AGENT_INSTRUCTIONS.md) — the trace-writing protocol in detail
- [`_attachments/agent-setup/README.md`](_attachments/agent-setup/README.md) — how the wiring works
- Per-agent manual setup: `_attachments/agent-setup/{claude-code,codex,copilot}/INSTALL.md`

## Persistent-memory protocol (the whole idea, in 4 steps)

```
1. Read root CLAUDE.md / AGENTS.md
2. If project work → read 01_Projects/<X>/CLAUDE.md + recent traces
3. Do the work
4. Append decisions to the project CLAUDE.md, write a trace
```

## Why I built this

Honestly? I saw a few projects like this floating around online, thought it looked cool, and
wanted to try making my own version.

Nothing here is groundbreaking — most of it is pretty standard practice, and there are more
sophisticated systems out there. But I built it the simple way, exactly how I'd explain it in my
own words, and that's kind of the point: it's approachable. If you're a beginner who's curious
about giving your AI agents a memory, I hope this is a friendly place to start.

There's plenty of room to improve it. Ideas, issues, and PRs are very welcome.

— Maj

## License

MIT with an OpenAI/Anthropic rider — see [LICENSE](LICENSE). PARA method by Tiago Forte. Claude Code by Anthropic;
Codex by OpenAI; Copilot by GitHub.
