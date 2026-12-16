#!/usr/bin/env bash
# One-shot installer for the Agent Vault (Obsidian + AI agent memory layer).
#
# Wires Claude Code / OpenAI Codex / GitHub Copilot to a PARA Obsidian vault so each agent
# orients from the vault and writes a trace to 05_Agents/Traces/.
#
# Safe & idempotent. Never clobbers existing agent hooks without telling you.
#
# Usage:
#   ./setup.sh
#   VAULT_PATH=~/Documents/MyVault AGENTS=claude,codex,copilot NONINTERACTIVE=1 ./setup.sh
#   WITH_SEARCH=1 ./setup.sh     # also install the vault search MCP server (needs Python 3.9+)

set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

c_cyan='\033[36m'; c_grn='\033[32m'; c_yel='\033[33m'; c_mag='\033[35m'; c_red='\033[31m'; c_dim='\033[2m'; c_off='\033[0m'
hd()   { printf "\n${c_cyan}== %s ==${c_off}\n" "$1"; }
ok()   { printf "  ${c_grn}[ok]${c_off} %s\n" "$1"; }
info() { printf "  ${c_yel}..${c_off}  %s\n" "$1"; }
warn() { printf "  ${c_mag}[!]${c_off} %s\n" "$1"; }
err()  { printf "  ${c_red}[x]${c_off} %s\n" "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }

NONINTERACTIVE="${NONINTERACTIVE:-}"
ask() { # ask "question" "default"
  local def="$2"
  if [ -n "$NONINTERACTIVE" ]; then echo "$def"; return; fi
  local ans; read -r -p "$1 [$def]: " ans || true
  if [ -z "$ans" ]; then echo "$def"; else echo "$ans"; fi
}
yesno() { # yesno "question" "Y"|"N"
  local def="${2:-Y}"
  if [ -n "$NONINTERACTIVE" ]; then [ "$def" = "Y" ]; return; fi
  local hint="y/N"; [ "$def" = "Y" ] && hint="Y/n"
  local ans; read -r -p "$1 [$hint]: " ans || true
  ans="$(printf '%s' "$ans" | tr '[:upper:]' '[:lower:]')"
  [ -z "$ans" ] && ans="$(printf '%s' "$def" | tr '[:upper:]' '[:lower:]')"
  [ "$ans" = "y" ] || [ "$ans" = "yes" ]
}

printf "\n  Agent Vault — setup\n"
printf "  ${c_dim}PARA Obsidian vault + persistent memory for Claude Code / Codex / Copilot${c_off}\n"

# --------------------------------------------------------------------------
hd "Preflight"
# --------------------------------------------------------------------------
if have node; then ok "node: $(node --version)"; else err "Node.js not found. Install LTS from https://nodejs.org and re-run."; exit 1; fi

# --------------------------------------------------------------------------
hd "Vault location"
# --------------------------------------------------------------------------
VAULT_PATH="${VAULT_PATH:-}"
if [ -z "$VAULT_PATH" ]; then
  echo "  Where should your vault live?"
  echo "    - Press Enter to use THIS folder:"
  printf "      ${c_dim}%s${c_off}\n" "$REPO_ROOT"
  echo "    - Or type a path to an existing vault, or a new path to create one."
  VAULT_PATH="$(ask "  Vault path" "$REPO_ROOT")"
fi
# expand ~ and make absolute
VAULT_PATH="${VAULT_PATH/#\~/$HOME}"
mkdir -p "$VAULT_PATH" 2>/dev/null || true
VAULT_PATH="$(cd "$VAULT_PATH" 2>/dev/null && pwd || echo "$VAULT_PATH")"

if [ "$VAULT_PATH" = "$REPO_ROOT" ]; then
  ok "Using this folder as the vault."
elif [ -d "$VAULT_PATH/01_Projects" ]; then
  ok "Existing vault found: $VAULT_PATH"
else
  if yesno "  Populate '$VAULT_PATH' from the template structure?" "Y"; then
    info "Copying template..."
    # copy everything except VCS metadata
    (cd "$REPO_ROOT" && tar --exclude='./.git' -cf - .) | (cd "$VAULT_PATH" && tar -xf -)
    ok "Template copied to $VAULT_PATH"
  else
    ok "Using $VAULT_PATH as-is."
  fi
fi

# --------------------------------------------------------------------------
hd "Central config (~/.agent-vault)"
# --------------------------------------------------------------------------
AV="$HOME/.agent-vault"
mkdir -p "$AV"
printf '{ "vaultPath": "%s" }\n' "$VAULT_PATH" > "$AV/config.json"
ok "Wrote ~/.agent-vault/config.json -> $VAULT_PATH"
cp "$REPO_ROOT/_attachments/agent-setup/shared/write-trace.js" "$AV/write-trace.js"
cp "$REPO_ROOT/_attachments/agent-setup/shared/codex-trace.js" "$AV/codex-trace.js"
ok "Copied trace scripts to ~/.agent-vault/"
mkdir -p "$VAULT_PATH/05_Agents/Traces"

# --------------------------------------------------------------------------
hd "Choose agents"
# --------------------------------------------------------------------------
AGENTS="${AGENTS:-}"
if [ -z "$AGENTS" ]; then
  det=""
  have claude && det="${det}claude,"
  have codex  && det="${det}codex,"
  have code   && det="${det}copilot,"
  [ -z "$det" ] && det="claude,codex,copilot,"
  det="${det%,}"
  echo "  Detected/available: $det"
  AGENTS="$(ask "  Which agents to wire up (comma-separated)" "$det")"
fi
ok "Wiring: $AGENTS"
case ",$AGENTS," in *,claude,*) DO_CLAUDE=1;; esac
case ",$AGENTS," in *,codex,*)  DO_CODEX=1;; esac
case ",$AGENTS," in *,copilot,*) DO_COPILOT=1;; esac

# --------------------------------------------------------------------------
# Claude Code
# --------------------------------------------------------------------------
if [ "${DO_CLAUDE:-}" = "1" ]; then
  hd "Claude Code"
  mkdir -p "$HOME/.claude"
  SETTINGS="$HOME/.claude/settings.json"
  CMD='node "$HOME/.agent-vault/write-trace.js"'
  node - "$SETTINGS" "$CMD" <<'NODE'
const fs = require('fs');
const [,, settingsPath, cmd] = process.argv;
const entry = { matcher: "", hooks: [{ type: "command", command: cmd }] };
const hooks = { Stop: [entry], SessionEnd: [entry] };
let obj = {};
if (fs.existsSync(settingsPath)) {
  const raw = fs.readFileSync(settingsPath, 'utf8');
  if (raw.includes('write-trace')) { console.log('  [ok] Hook already present in settings.json'); process.exit(0); }
  try { obj = JSON.parse(raw.replace(/^\uFEFF/, '')); } catch (e) {
    console.log('  [!] settings.json is not valid JSON (' + e.message + '). Not touching it. Add manually:');
    console.log(JSON.stringify({ hooks }, null, 2));
    process.exit(0);
  }
  if (obj.hooks) {
    console.log('  [!] settings.json already has a "hooks" section. Add manually:');
    console.log(JSON.stringify({ hooks }, null, 2));
    process.exit(0);
  }
}
obj.hooks = hooks;
fs.writeFileSync(settingsPath, JSON.stringify(obj, null, 2));
console.log('  [ok] Wrote trace hook into ~/.claude/settings.json');
NODE
  ok "Claude Code traces -> $VAULT_PATH/05_Agents/Traces/"
fi

# --------------------------------------------------------------------------
# OpenAI Codex
# --------------------------------------------------------------------------
if [ "${DO_CODEX:-}" = "1" ]; then
  hd "OpenAI Codex CLI"
  mkdir -p "$HOME/.codex"
  CFG="$HOME/.codex/config.toml"
  NOTIFY="notify = [\"node\", \"$AV/codex-trace.js\"]"
  touch "$CFG"
  if grep -q 'codex-trace' "$CFG"; then
    ok "notify hook already present in config.toml"
  elif grep -Eq '^[[:space:]]*notify[[:space:]]*=' "$CFG"; then
    warn "config.toml already defines 'notify'. Not overwriting. Add a wrapper that also calls:"
    printf "    ${c_dim}%s${c_off}\n" "$NOTIFY"
  else
    # At the top: below a [table] header the key would belong to that table
    tmp="$(mktemp)"
    { printf '# Agent Vault trace hook\n%s\n\n' "$NOTIFY"; cat "$CFG"; } > "$tmp" && cat "$tmp" > "$CFG"; rm -f "$tmp"
    ok "Added notify hook to ~/.codex/config.toml"
  fi
  ok "Codex traces -> $VAULT_PATH/05_Agents/Traces/"
fi

# --------------------------------------------------------------------------
# GitHub Copilot
# --------------------------------------------------------------------------
if [ "${DO_COPILOT:-}" = "1" ]; then
  hd "GitHub Copilot"
  mkdir -p "$VAULT_PATH/.github"
  cp "$REPO_ROOT/_attachments/agent-setup/copilot/copilot-instructions.md" "$VAULT_PATH/.github/copilot-instructions.md"
  ok "Wrote .github/copilot-instructions.md in the vault"
  if [ ! -f "$VAULT_PATH/AGENTS.md" ]; then
    cp "$REPO_ROOT/AGENTS.md" "$VAULT_PATH/AGENTS.md"; ok "Added AGENTS.md to the vault"
  fi
  info "In VS Code, enable: Copilot > Chat > Code Generation: Use Instruction Files"
fi

# --------------------------------------------------------------------------
hd "Optional: vault search for agents (MCP)"
# --------------------------------------------------------------------------
if [ -n "${WITH_SEARCH:-}" ] || { [ -z "$NONINTERACTIVE" ] && yesno "  Let agents search the vault through a local MCP server? (needs Python 3.9+)" "Y"; }; then
  PY=""
  for c in python3 python; do
    if have "$c" && PY="$("$c" -c "import sqlite3, sys; sqlite3.connect(':memory:').execute('create virtual table t using fts5(x)'); assert sys.version_info >= (3, 9) and sqlite3.sqlite_version_info >= (3, 35); print(sys.executable)" 2>/dev/null)" && [ -n "$PY" ]; then break; fi
    PY=""
  done
  if [ -z "$PY" ]; then
    warn "No Python 3.9+ with SQLite 3.35+ found. Install it and re-run with WITH_SEARCH=1."
  else
    ok "python: $PY"
    mkdir -p "$AV/vault-search/vault_search"
    cp "$REPO_ROOT/_attachments/vault-search/vault-search.py" "$AV/vault-search/"
    cp "$REPO_ROOT/_attachments/vault-search/vault_search/"*.py "$AV/vault-search/vault_search/"
    SEARCH="$AV/vault-search/vault-search.py"
    ok "Copied vault-search to ~/.agent-vault/vault-search/"
    info "Building the index (a large vault can take a minute or two)..."
    "$PY" "$SEARCH" index --vault "$VAULT_PATH" || warn "Index failed. Run it again later: \"$PY\" \"$SEARCH\" index"

    if [ "${DO_CLAUDE:-}" = "1" ]; then
      manual="claude mcp add --scope user agent-vault -- \"$PY\" \"$SEARCH\" mcp"
      if ! have claude; then info "Claude Code CLI not in PATH. Register later: $manual"
      elif claude mcp get agent-vault >/dev/null 2>&1; then ok "Claude Code: MCP server already registered"
      elif claude mcp add --scope user agent-vault -- "$PY" "$SEARCH" mcp >/dev/null 2>&1; then ok "Claude Code: MCP server registered"
      else warn "Register it by hand: $manual"; fi
    fi
    if [ "${DO_CODEX:-}" = "1" ]; then
      if grep -Eq '^[[:space:]]*\[mcp_servers\.agent-vault\]' "$CFG"; then ok "Codex: MCP server already in config.toml"
      else
        printf '\n[mcp_servers.agent-vault]\ncommand = "%s"\nargs = ["%s", "mcp"]\n' "$PY" "$SEARCH" >> "$CFG"
        ok "Codex: MCP server added to ~/.codex/config.toml"
      fi
    fi
    if [ "${DO_COPILOT:-}" = "1" ]; then
      MCP_JSON="$VAULT_PATH/.vscode/mcp.json"
      mcp_text="$(printf '{\n  "servers": {\n    "agent-vault": { "type": "stdio", "command": "%s", "args": ["%s", "mcp"] }\n  }\n}' "$PY" "$SEARCH")"
      if [ ! -f "$MCP_JSON" ]; then
        mkdir -p "$VAULT_PATH/.vscode"; printf '%s\n' "$mcp_text" > "$MCP_JSON"
        ok "Copilot: wrote .vscode/mcp.json in the vault"
      elif grep -q 'agent-vault' "$MCP_JSON"; then ok "Copilot: MCP server already in .vscode/mcp.json"
      else warn ".vscode/mcp.json exists. Merge this by hand:"; printf '%s\n' "$mcp_text"; fi
    fi
  fi
else
  info "Skipped. Re-run with WITH_SEARCH=1 to add it."
fi

# --------------------------------------------------------------------------
hd "Optional: git backup"
# --------------------------------------------------------------------------
if [ -z "${SKIP_BACKUP:-}" ] && yesno "  Initialize git + a secret-scan pre-commit hook in the vault?" "N"; then
  ( cd "$VAULT_PATH" && {
      [ -d .git ] || { git init -q && git branch -M main; }
      ok "git ready"
      scanner="$VAULT_PATH/_attachments/sync-setup/pre-commit-secret-scan.sh"
      if [ -f "$scanner" ] && [ -d .git ]; then
        cp "$scanner" .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
        ok "Installed pre-commit secret scanner (best-effort, bypassable with --no-verify)"
      else
        warn "Secret scanner not found; skipping hook install."
      fi
      info "For nightly push + GitHub, see docs/SYNC.md."
  } )
fi

# --------------------------------------------------------------------------
hd "Done"
# --------------------------------------------------------------------------
ok "Vault:   $VAULT_PATH"
ok "Config:  ~/.agent-vault/config.json"
ok "Agents:  $AGENTS"
printf "\n  ${c_yel}Next:${c_off}\n"
echo "   1. Open the vault in Obsidian (Open folder as vault); install the Dataview plugin."
echo "   2. Start a Claude Code or Codex session inside the vault; check 05_Agents/Traces/."
echo "   3. Read docs/START_HERE.md inside the vault."
echo ""
