# Claude Code → Vault trace hook

**What it does:** every Claude Code session (CLI *and* the VS Code / JetBrains extension —
they share `~/.claude/settings.json`) writes **one trace `.md`** to
`<your vault>/05_Agents/Traces/` when the turn/session ends. The trace contains the
prompt, a summary of the final answer, tool-call counts, the model, and a project link
(auto-detected when you run from inside `01_Projects/<Project>/`).

**Cost:** $0 — the hook reads the local transcript, no API calls. **Runtime:** ~100ms.
**Safety:** the hook is written to *never* block Claude Code (any error → exit 0).

> The one-shot installer (`setup.ps1` / `setup.sh` at the repo root) does all of this
> for you. The steps below are the manual equivalent / reference.

## How it resolves your vault path

The hook script does **not** hardcode a path. It looks for the vault in this order:

1. env var `AGENT_VAULT_PATH`
2. `~/.agent-vault/config.json` → `{ "vaultPath": "..." }`  ← written by the installer
3. `~/Documents/MyVault` (fallback)

## Manual setup

### 1. Copy the hook + write the config

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.agent-vault" | Out-Null
Copy-Item ".\_attachments\agent-setup\shared\write-trace.js" "$HOME\.agent-vault\write-trace.js"
'{ "vaultPath": "' + ($PWD.Path -replace '\\','/') + '" }' | Set-Content "$HOME\.agent-vault\config.json"
```

**macOS / Linux (bash):**
```bash
mkdir -p "$HOME/.agent-vault"
cp ./_attachments/agent-setup/shared/write-trace.js "$HOME/.agent-vault/write-trace.js"
printf '{ "vaultPath": "%s" }\n' "$PWD" > "$HOME/.agent-vault/config.json"
```

### 2. Merge the hook into `~/.claude/settings.json` (do NOT overwrite)

If you already have a `settings.json` (model, theme, etc.), add only the `hooks` block.
The command differs by OS:

- **Windows:** `node "C:/Users/<you>/.agent-vault/write-trace.js"` (absolute: the hook may run in Git Bash,
  PowerShell or cmd, and no home variable works in all three)
- **macOS / Linux:** `node "$HOME/.agent-vault/write-trace.js"`

See [`settings.snippet.json`](settings.snippet.json) for the Windows form; replace `<you>`. Register both
`Stop` and `SessionEnd` so a trace is written even if a session is closed abruptly.

If `~/.claude/settings.json` does not exist yet, you can copy the snippet wholesale (after that replacement).

### 3. Optional: let Claude search the vault (MCP)

Copy `_attachments/vault-search/` to `~/.agent-vault/vault-search/`, then (Python 3.9+):

```bash
claude mcp add --scope user agent-vault -- python3 "$HOME/.agent-vault/vault-search/vault-search.py" mcp
```

On Windows use `python` and the absolute path. Check it with `claude mcp list`. Details:
[vault-search](../../vault-search/README.md).

### 4. Test

```
claude
```
Ask anything, then `/exit`. A new `YYYY-MM-DD_<sid>_<slug>.md` should appear in
`<your vault>/05_Agents/Traces/`.

## Troubleshooting

- **No file appears:** run `claude --debug` to see hook stderr.
- **`node` not recognized:** install Node.js LTS from <https://nodejs.org>.
- **Bad JSON in settings:** validate with `node -e "JSON.parse(require('fs').readFileSync(process.env.USERPROFILE+'/.claude/settings.json'))"`.

## Disable

Remove the `hooks` block from `~/.claude/settings.json`. The script stays on disk but never runs.
