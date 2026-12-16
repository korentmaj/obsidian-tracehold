# OpenAI Codex CLI → Vault traces

Codex gets the vault two ways:

1. **Orientation (read):** Codex automatically reads an `AGENTS.md` file at the root of the
   directory it runs in. The vault ships with an `AGENTS.md` (generated from `CLAUDE.md`) so
   Codex follows the same persistent-memory protocol.
2. **Traces (write):** Codex's `notify` hook runs `codex-trace.js` after each agent turn,
   which writes a trace `.md` into `<your vault>/05_Agents/Traces/`.

> The one-shot installer (`setup.ps1` / `setup.sh`) does both for you. Manual steps below.

## How it resolves your vault path

`codex-trace.js` resolves the vault the same way every trace writer does:
`AGENT_VAULT_PATH` env → `~/.agent-vault/config.json` → `~/Documents/MyVault`.

## Manual setup

### 1. Copy the trace script (and config, if not already done)

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.agent-vault" | Out-Null
Copy-Item ".\_attachments\agent-setup\shared\codex-trace.js" "$HOME\.agent-vault\codex-trace.js"
'{ "vaultPath": "' + ($PWD.Path -replace '\\','/') + '" }' | Set-Content "$HOME\.agent-vault\config.json"
```

**macOS / Linux (bash):**
```bash
mkdir -p "$HOME/.agent-vault"
cp ./_attachments/agent-setup/shared/codex-trace.js "$HOME/.agent-vault/codex-trace.js"
printf '{ "vaultPath": "%s" }\n' "$PWD" > "$HOME/.agent-vault/config.json"
```

### 2. Register the notify hook in `~/.codex/config.toml`

Add (or merge) this line, using the **absolute** path to the script:

```toml
notify = ["node", "/home/you/.agent-vault/codex-trace.js"]
```

Put it at the **top** of the file, above the first `[table]` header: below one, TOML reads it as part of that table.
See [`config.toml.snippet`](config.toml.snippet). If you already use `notify` for desktop
notifications, point it at a small wrapper that calls both — Codex allows only one `notify`.

### 3. Make sure Codex sees `AGENTS.md`

Run `codex` from inside your vault (or a project folder under it). Codex walks up looking for
`AGENTS.md`; the vault root has one. Working inside `01_Projects/<Project>/` also picks up that
project's `CLAUDE.md`/`AGENTS.md` if present.

### 4. Optional: let Codex search the vault (MCP)

Copy `_attachments/vault-search/` to `~/.agent-vault/vault-search/` and add to `~/.codex/config.toml` (Python 3.9+,
absolute paths):

```toml
[mcp_servers.agent-vault]
command = "python3"
args = ["/home/you/.agent-vault/vault-search/vault-search.py", "mcp"]
```

Details: [vault-search](../../vault-search/README.md).

### 5. Test

```
codex
```
Do a short task, let the turn complete. A trace tagged `[agent-trace, codex]` should appear in
`<your vault>/05_Agents/Traces/`.

## Notes & caveats

- The Codex rollout/notify schema varies between Codex versions; `codex-trace.js` parses
  defensively and falls back to the notify payload. If a field is missing the trace still writes,
  just with less detail.
- If `notify` doesn't fire on your Codex version, you still get orientation via `AGENTS.md`,
  and you can capture traces manually with the backfill prompt in
  [`docs/COWORK_START_PROMPT.md`](../../../docs/COWORK_START_PROMPT.md).

## Troubleshooting

- **No trace:** confirm `node --version` works, the `notify` path is absolute and correct, and
  `~/.agent-vault/config.json` points at your vault.
- **Trace in the wrong vault:** fix `vaultPath` in `~/.agent-vault/config.json` or set
  `AGENT_VAULT_PATH`.
