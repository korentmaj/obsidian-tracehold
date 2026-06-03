<#
.SYNOPSIS
  One-shot installer for the Agent Vault (Obsidian + AI agent memory layer).

.DESCRIPTION
  Interactive setup that:
    1. Decides where your vault lives (use this folder, an existing vault, or create a new one).
    2. Writes ~/.agent-vault/config.json and copies the trace scripts there (one central config).
    3. Wires up the agents you choose: Claude Code, OpenAI Codex, GitHub Copilot.
    4. (Optional) git init + secret-scan pre-commit + nightly backup.

  Safe and idempotent. It never overwrites existing agent config without asking; if it finds
  existing hooks it prints a snippet for you to merge by hand instead of clobbering them.

.EXAMPLE
  ./setup.ps1
  ./setup.ps1 -VaultPath "$HOME\Documents\MyVault" -Agents claude,codex,copilot -NonInteractive
#>
[CmdletBinding()]
param(
  [string]$VaultPath,
  [ValidateSet('claude','codex','copilot')]
  [string[]]$Agents,
  [switch]$NonInteractive,
  [switch]$SkipBackup
)

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

function Hd($t) { Write-Host ""; Write-Host "== $t ==" -ForegroundColor Cyan }
function OK($m)   { Write-Host "  [ok] $m"   -ForegroundColor Green }
function Info($m) { Write-Host "  ..  $m"    -ForegroundColor Yellow }
function Warn($m) { Write-Host "  [!] $m"    -ForegroundColor Magenta }
function Err($m)  { Write-Host "  [x] $m"    -ForegroundColor Red }
function Ask($q, $default) {
  if ($NonInteractive) { return $default }
  $a = Read-Host "$q [$default]"
  if ([string]::IsNullOrWhiteSpace($a)) { return $default }
  return $a
}
function YesNo($q, $defaultYes = $true) {
  if ($NonInteractive) { return $defaultYes }
  $d = if ($defaultYes) { 'Y/n' } else { 'y/N' }
  $a = (Read-Host "$q [$d]").Trim().ToLower()
  if ($a -eq '') { return $defaultYes }
  return ($a -eq 'y' -or $a -eq 'yes')
}
function Have($exe) { $null -ne (Get-Command $exe -ErrorAction SilentlyContinue) }

Write-Host ""
Write-Host "  Agent Vault - setup" -ForegroundColor White
Write-Host "  PARA Obsidian vault + persistent memory for Claude Code / Codex / Copilot" -ForegroundColor DarkGray

# ---------------------------------------------------------------------------
Hd "Preflight"
# ---------------------------------------------------------------------------
if (Have node) { OK "node: $(node --version)" }
else { Err "Node.js not found in PATH. Install LTS from https://nodejs.org and re-run."; exit 1 }

# ---------------------------------------------------------------------------
Hd "Vault location"
# ---------------------------------------------------------------------------
if (-not $VaultPath) {
  Write-Host "  Where should your vault live?"
  Write-Host "    - Press Enter to use THIS folder as your vault:"
  Write-Host "      $RepoRoot" -ForegroundColor DarkGray
  Write-Host "    - Or type a path to an existing vault, or a new path to create one."
  $VaultPath = Ask "  Vault path" $RepoRoot
}
$VaultPath = $VaultPath.Trim('"').Trim()
try { $VaultPath = [System.IO.Path]::GetFullPath($VaultPath) } catch {}

$usingThisFolder = ($VaultPath -eq [System.IO.Path]::GetFullPath($RepoRoot))

if ($usingThisFolder) {
  OK "Using this folder as the vault."
}
elseif (Test-Path $VaultPath) {
  $hasPara = Test-Path (Join-Path $VaultPath '01_Projects')
  if ($hasPara) { OK "Existing vault found: $VaultPath" }
  else {
    if (YesNo "  Folder exists but looks empty of PARA structure. Copy the template into it?") {
      Info "Copying template structure..."
      robocopy $RepoRoot $VaultPath /E /XD ".git" ".github" | Out-Null
      # .github copied separately below; copy core dot-folders robocopy may skip
      OK "Template copied to $VaultPath"
    } else { OK "Using $VaultPath as-is." }
  }
}
else {
  if (YesNo "  '$VaultPath' does not exist. Create it from the template?") {
    Info "Creating vault from template..."
    New-Item -ItemType Directory -Force -Path $VaultPath | Out-Null
    robocopy $RepoRoot $VaultPath /E /XD ".git" | Out-Null
    OK "Vault created at $VaultPath"
  } else { Err "No vault. Aborting."; exit 1 }
}

$VaultFwd = $VaultPath -replace '\\','/'

# ---------------------------------------------------------------------------
Hd "Central config (~/.agent-vault)"
# ---------------------------------------------------------------------------
$AgentVaultDir = Join-Path $HOME '.agent-vault'
New-Item -ItemType Directory -Force -Path $AgentVaultDir | Out-Null
"{ ""vaultPath"": ""$VaultFwd"" }" | Set-Content -Encoding utf8 (Join-Path $AgentVaultDir 'config.json')
OK "Wrote ~/.agent-vault/config.json -> $VaultFwd"

$sharedSrc = Join-Path $RepoRoot '_attachments\agent-setup\shared'
Copy-Item (Join-Path $sharedSrc 'write-trace.js') (Join-Path $AgentVaultDir 'write-trace.js') -Force
Copy-Item (Join-Path $sharedSrc 'codex-trace.js') (Join-Path $AgentVaultDir 'codex-trace.js') -Force
OK "Copied trace scripts to ~/.agent-vault/"

# Ensure the trace folder exists in the vault
New-Item -ItemType Directory -Force -Path (Join-Path $VaultPath '05_Agents\Traces') | Out-Null

# ---------------------------------------------------------------------------
Hd "Choose agents"
# ---------------------------------------------------------------------------
if (-not $Agents -or $Agents.Count -eq 0) {
  $detected = @()
  if (Have claude) { $detected += 'claude' }
  if (Have codex)  { $detected += 'codex' }
  if (Have code)   { $detected += 'copilot' }
  if ($detected.Count -eq 0) { $detected = @('claude','codex','copilot') }
  Write-Host "  Detected/available: $($detected -join ', ')"
  $sel = Ask "  Which agents to wire up (comma-separated: claude,codex,copilot)" ($detected -join ',')
  $Agents = $sel.Split(',') | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ }
}
OK "Wiring: $($Agents -join ', ')"

# ---------------------------------------------------------------------------
# Claude Code
# ---------------------------------------------------------------------------
if ($Agents -contains 'claude') {
  Hd "Claude Code"
  $claudeDir = Join-Path $HOME '.claude'
  New-Item -ItemType Directory -Force -Path $claudeDir | Out-Null
  $settingsPath = Join-Path $claudeDir 'settings.json'
  $cmd = 'node "%USERPROFILE%/.agent-vault/write-trace.js"'
  $hookEntry = @{ matcher = ''; hooks = @(@{ type = 'command'; command = $cmd }) }
  $hooksObj  = @{ Stop = @($hookEntry); SessionEnd = @($hookEntry) }

  if (Test-Path $settingsPath) {
    $raw = Get-Content $settingsPath -Raw
    if ($raw -match 'write-trace') {
      OK "Hook already present in settings.json"
    }
    elseif ($raw -match '"hooks"') {
      Warn "settings.json already has a 'hooks' section. Not overwriting."
      Warn "Add this manually (merge under existing hooks):"
      Write-Host (@{ hooks = $hooksObj } | ConvertTo-Json -Depth 10) -ForegroundColor DarkGray
    }
    else {
      $obj = $raw | ConvertFrom-Json
      $obj | Add-Member -NotePropertyName hooks -NotePropertyValue $hooksObj -Force
      $obj | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 $settingsPath
      OK "Merged hook into existing settings.json"
    }
  }
  else {
    @{ hooks = $hooksObj } | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 $settingsPath
    OK "Created ~/.claude/settings.json with trace hook"
  }
  OK "Claude Code traces -> $VaultFwd/05_Agents/Traces/"
}

# ---------------------------------------------------------------------------
# OpenAI Codex
# ---------------------------------------------------------------------------
if ($Agents -contains 'codex') {
  Hd "OpenAI Codex CLI"
  $codexDir = Join-Path $HOME '.codex'
  New-Item -ItemType Directory -Force -Path $codexDir | Out-Null
  $cfgPath = Join-Path $codexDir 'config.toml'
  $scriptFwd = ($AgentVaultDir -replace '\\','/') + '/codex-trace.js'
  $notifyLine = "notify = [""node"", ""$scriptFwd""]"

  $cfg = if (Test-Path $cfgPath) { Get-Content $cfgPath -Raw } else { '' }
  if ($cfg -match 'codex-trace') {
    OK "notify hook already present in config.toml"
  }
  elseif ($cfg -match '(?m)^\s*notify\s*=') {
    Warn "config.toml already defines 'notify'. Not overwriting. Add a wrapper that also calls:"
    Write-Host "  $notifyLine" -ForegroundColor DarkGray
  }
  else {
    Add-Content -Encoding utf8 -Path $cfgPath -Value "`n# Agent Vault trace hook`n$notifyLine`n"
    OK "Added notify hook to ~/.codex/config.toml"
  }
  OK "Codex traces -> $VaultFwd/05_Agents/Traces/"
}

# ---------------------------------------------------------------------------
# GitHub Copilot
# ---------------------------------------------------------------------------
if ($Agents -contains 'copilot') {
  Hd "GitHub Copilot"
  $ghDir = Join-Path $VaultPath '.github'
  New-Item -ItemType Directory -Force -Path $ghDir | Out-Null
  $src = Join-Path $RepoRoot '_attachments\agent-setup\copilot\copilot-instructions.md'
  Copy-Item $src (Join-Path $ghDir 'copilot-instructions.md') -Force
  OK "Wrote .github/copilot-instructions.md in the vault"
  if (-not (Test-Path (Join-Path $VaultPath 'AGENTS.md'))) {
    Copy-Item (Join-Path $RepoRoot 'AGENTS.md') (Join-Path $VaultPath 'AGENTS.md') -Force
    OK "Added AGENTS.md to the vault"
  }
  Info "In VS Code, enable: Copilot > Chat > Code Generation: Use Instruction Files"
}

# ---------------------------------------------------------------------------
# Optional: git + backup
# ---------------------------------------------------------------------------
if (-not $SkipBackup) {
  Hd "Optional: git + secret-scan + nightly backup"
  if (YesNo "  Set up local git, pre-commit secret scan, and nightly backup now?" $false) {
    $syncSetup = Join-Path $VaultPath '_attachments\sync-setup\setup-all.ps1'
    if (Test-Path $syncSetup) {
      & $syncSetup -VaultPath $VaultPath
    } else { Warn "setup-all.ps1 not found at $syncSetup" }
  } else { Info "Skipped. Run _attachments/sync-setup/setup-all.ps1 later if you want it." }
}

# ---------------------------------------------------------------------------
Hd "Done"
# ---------------------------------------------------------------------------
OK "Vault:   $VaultPath"
OK "Config:  ~/.agent-vault/config.json"
OK "Agents:  $($Agents -join ', ')"
Write-Host ""
Write-Host "  Next:" -ForegroundColor Yellow
Write-Host "   1. Open the vault in Obsidian (Open folder as vault) and install the Dataview plugin."
Write-Host "   2. Start a Claude Code or Codex session inside the vault and check"
Write-Host "      05_Agents/Traces/ for a new trace file."
Write-Host "   3. Read docs/START_HERE.md inside the vault."
Write-Host ""
