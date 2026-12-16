<p align="center">
  <img src="assets/demo.gif" alt="Obsidian Tracehold" width="720" />
</p>

# Obsidian Tracehold

**An Obsidian vault that gives your AI coding agents a memory.** Claude Code, OpenAI Codex and GitHub Copilot read it
before they work and log what they did after. Everything is plain Markdown on your disk.

```bash
git clone https://github.com/korentmaj/obsidian-tracehold && cd obsidian-tracehold && ./setup.sh
```

Windows (PowerShell):

```powershell
git clone https://github.com/korentmaj/obsidian-tracehold; cd obsidian-tracehold; powershell -ExecutionPolicy Bypass -File setup.ps1
```

In daily use: my own vault, built on the same structure, has 10k+ notes, 4k+ of them agent traces.

The installer asks where your vault should live (this folder, an existing vault or a new one) and which agents to
connect. It does not overwrite agent settings you already have. It needs [Node.js](https://nodejs.org); the optional
search also needs Python 3.9+.

## Why

Agents start every session from zero. Ask one to "do X for project Y" and it has no idea what the last three sessions
did. The fix is one convention:

> **Read the vault before working. Write a trace after working.**

```
You ──▶ Claude Code / Codex / Copilot ──▶ does work
                     │
                     ├─ before: reads CLAUDE.md / AGENTS.md + recent traces
                     └─ after:  writes 05_Agents/Traces/2026-06-03_a1b2_<slug>.md
```

The next agent, whichever one it is, picks up from there.

## Search (MCP server)

Once there are a few hundred traces, reading folders is slow. The optional MCP server lets an agent ask the vault:

| Tool | What it does |
|------|--------------|
| `search_vault` | Full-text search over all notes, optionally in one project |
| `recent_traces` | What the last agents did, optionally in one project |
| `read_note` | Opens one note |

It runs locally, only reads, and uses nothing but the Python standard library. Say yes when the installer asks, or
re-run it with `WITH_SEARCH=1 ./setup.sh` / `setup.ps1 -WithSearch`. The same search works from a terminal:

```bash
python3 ~/.agent-vault/vault-search/vault-search.py "why did we pick postgres"
```

Semantic search with local embeddings is an optional add-on. Details and settings:
[`_attachments/vault-search`](_attachments/vault-search/README.md).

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
08_Knowledge/     Permanent notes + MOCs (briefs for groups of projects)
99_Templates/     Templates for everything above
_attachments/     Scripts, hooks, skills
  agent-setup/    ← all the agent wiring (per-agent INSTALL guides)
  vault-search/   Optional: search + MCP server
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
