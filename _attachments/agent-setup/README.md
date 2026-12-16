# Agent setup

Wiring that connects AI coding agents to this vault, so each one **(1) orients itself** from the
vault before working and **(2) leaves a trace** of what it did in `05_Agents/Traces/`.

Three agents are supported:

| Agent | Orientation file (read) | Traces (write) | How traces are written |
|-------|------------------------|----------------|------------------------|
| **Claude Code** (CLI + IDE ext) | `CLAUDE.md` | automatic | `Stop` / `SessionEnd` hook → `write-trace.js` |
| **OpenAI Codex CLI** | `AGENTS.md` | automatic | `notify` hook → `codex-trace.js` |
| **GitHub Copilot** (VS Code) | `.github/copilot-instructions.md` + `AGENTS.md` | agent-written | instruction tells Copilot to write the trace |

## Layout

```
agent-setup/
  shared/
    write-trace.js          # Claude Code hook (path-configurable, $0, never blocks)
    codex-trace.js          # Codex notify hook (path-configurable, $0, never blocks)
  claude-code/
    INSTALL.md
    settings.snippet.json
  codex/
    INSTALL.md
    config.toml.snippet
  copilot/
    INSTALL.md
    copilot-instructions.md
  ../vault-search/          # optional: search + MCP server for agents (see its README)
  backfill/                 # optional: import PAST sessions into traces (see its README)
```

## One central config — no hardcoded paths

The installer copies the trace scripts to `~/.agent-vault/` and writes
`~/.agent-vault/config.json`:

```json
{ "vaultPath": "/absolute/path/to/your/vault" }
```

Every trace writer resolves the vault in this order:
`AGENT_VAULT_PATH` env → `~/.agent-vault/config.json` → `~/Documents/MyVault`.
Move your vault later? Edit that one file.

## Install

Run the one-shot installer at the repo root — `setup.ps1` (Windows) or `setup.sh` (macOS/Linux).
It detects which agents you have, asks for your vault location, and wires up everything above.

Add `-WithSearch` (Windows) or `WITH_SEARCH=1` (macOS/Linux) to also register the
[vault search MCP server](../vault-search/README.md). It needs Python; the trace hooks do not.

For manual / per-agent setup, see each subfolder's `INSTALL.md`.
