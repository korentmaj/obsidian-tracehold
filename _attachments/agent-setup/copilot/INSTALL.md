# GitHub Copilot → Vault

GitHub Copilot (Chat and agent mode in VS Code) automatically reads a
`.github/copilot-instructions.md` file at the root of the open workspace. We use that to make
Copilot follow the same persistent-memory protocol as Claude Code and Codex.

**Key difference vs. Claude Code / Codex:** Copilot has **no end-of-session hook**, so traces
can't be written automatically by a background script. Instead, the instructions tell Copilot
(in agent mode, which can edit files) to **write its own trace** at the end of each task.

> The one-shot installer (`setup.ps1` / `setup.sh`) copies the instruction file for you.

## Manual setup

### 1. Copy the instruction file into your vault

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force -Path ".\.github" | Out-Null
Copy-Item ".\_attachments\agent-setup\copilot\copilot-instructions.md" ".\.github\copilot-instructions.md"
```

**macOS / Linux (bash):**
```bash
mkdir -p ./.github
cp ./_attachments/agent-setup/copilot/copilot-instructions.md ./.github/copilot-instructions.md
```

### 2. Enable instruction files in VS Code

Settings → search **"copilot instructions"** → ensure
`GitHub Copilot › Chat: Code Generation: Use Instruction Files` is **on**
(`github.copilot.chat.codeGeneration.useInstructionFiles": true`).

### 3. Open the vault as a workspace and use agent mode

Open the vault folder in VS Code. In Copilot Chat, switch to **Agent** mode (so it can read/write
files). Ask it to do project work — it will orient from `CLAUDE.md`/`AGENTS.md` and write a trace
to `05_Agents/Traces/` when done.

### 4. Optional: let Copilot search the vault (MCP)

Copy `_attachments/vault-search/` to `~/.agent-vault/vault-search/` and create `.vscode/mcp.json` in the vault
(Python 3.9+, absolute paths):

```json
{
  "servers": {
    "agent-vault": {
      "type": "stdio",
      "command": "python3",
      "args": ["/home/you/.agent-vault/vault-search/vault-search.py", "mcp"]
    }
  }
}
```

The tools then show up in Agent mode. Details: [vault-search](../../vault-search/README.md).

## Notes

- For pure (non-agent) Copilot Chat that can't write files, paste the backfill prompt from
  [`docs/COWORK_START_PROMPT.md`](../../../docs/COWORK_START_PROMPT.md) or ask it to print the
  trace markdown so you can save it.
- `AGENTS.md` at the vault root also works for Copilot's newer agent that reads `AGENTS.md`;
  having both `.github/copilot-instructions.md` and `AGENTS.md` covers all versions.
