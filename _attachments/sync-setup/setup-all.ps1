# setup-all.ps1
# One-click vault prod setup.
#
# Does:
#   1. git init + first commit
#   2. Install pre-commit secret-scan hook
#   3. gh repo create (private, push to GitHub - uses your gh auth)
#   4. Register Task Scheduler nightly backup task (3:00 AM daily)
#
# Run: PowerShell as Admin (for Task Scheduler RunLevel)
#   PS> cd $env:USERPROFILE\Documents\MyVault\_attachments\sync-setup
#   PS> .\setup-all.ps1
#
# Idempotent - safe to re-run.
#
# Git identity (-GitEmail / -GitName) defaults to your existing global git
# config (git config --global user.email / user.name). If neither a parameter
# nor a global config value is set, the script skips configuring git identity
# and leaves it to git's own defaults.

param(
    [string]$VaultPath = "$env:USERPROFILE\Documents\MyVault",
    [string]$RepoName = "MyVault",
    [string]$GitEmail = "",
    [string]$GitName  = "",
    [switch]$SkipGitHub,
    [switch]$SkipTaskScheduler
)

$ErrorActionPreference = "Continue"

function Section($title) {
    Write-Host ""
    Write-Host "========== $title ==========" -ForegroundColor Cyan
}

function OK($msg)   { Write-Host "  [OK] $msg" -ForegroundColor Green }
function INFO($msg) { Write-Host "  [..] $msg" -ForegroundColor Yellow }
function WARN($msg) { Write-Host "  [!!] $msg" -ForegroundColor Magenta }
function FAIL($msg) { Write-Host "  [XX] $msg" -ForegroundColor Red }

# ============================================================
# Phase 0: Preflight
# ============================================================
Section "Preflight"

if (-not (Test-Path $VaultPath)) {
    FAIL "Vault not found at $VaultPath"
    exit 1
}
OK "Vault found: $VaultPath"

# Check git
try { $null = git --version; OK "git installed" }
catch { FAIL "git not found in PATH. Install from git-scm.com"; exit 1 }

# Check gh
if (-not $SkipGitHub) {
    try {
        $null = gh --version
        OK "gh CLI installed"
        $authStatus = gh auth status 2>&1
        if ($LASTEXITCODE -ne 0) {
            WARN "gh not authenticated. Run: gh auth login"
            $SkipGitHub = $true
        } else {
            $whoami = (gh api user --jq .login 2>$null)
            OK "gh authenticated as: $whoami"
        }
    } catch {
        WARN "gh CLI not found. Install from cli.github.com or skip with -SkipGitHub"
        $SkipGitHub = $true
    }
}

Set-Location $VaultPath

# ============================================================
# Phase 1: Git init + first commit
# ============================================================
Section "Git init + initial commit"

if (Test-Path ".git") {
    OK "Git repo already initialized"
} else {
    INFO "Running git init..."
    git init | Out-Null
    git branch -M main
    OK "Git repo initialized (branch: main)"
}

# Resolve git identity: explicit param > existing global config > leave unset.
if (-not $GitEmail) { $GitEmail = (git config --global user.email 2>$null) }
if (-not $GitName)  { $GitName  = (git config --global user.name  2>$null) }

if ($GitEmail) { git config user.email $GitEmail }
if ($GitName)  { git config user.name  $GitName }

if ($GitEmail -or $GitName) {
    OK "Git config: $GitName <$GitEmail>"
} else {
    WARN "No git identity set. Configure with: git config --global user.name '<name>'; git config --global user.email '<email>'"
}

# ============================================================
# Phase 1.5: Install pre-commit hook (security gate)
# ============================================================
Section "Pre-commit secret-scan hook"

$hookInstaller = Join-Path $VaultPath "_attachments\sync-setup\install-pre-commit.ps1"
if (Test-Path $hookInstaller) {
    & $hookInstaller -VaultPath $VaultPath
} else {
    WARN "install-pre-commit.ps1 not found at $hookInstaller"
}

# ============================================================
# Phase 1.7: Create commit (after hook is installed so it can validate)
# ============================================================
Section "Initial commit (scan-protected)"

$status = git status --porcelain
if ($status) {
    $changeCount = ($status | Measure-Object -Line).Lines
    INFO "Staging $changeCount changes..."
    git add . | Out-Null

    $hasCommits = $false
    try {
        $null = git rev-parse --verify HEAD 2>&1
        if ($LASTEXITCODE -eq 0) { $hasCommits = $true }
    } catch { $hasCommits = $false }
    $global:LASTEXITCODE = 0

    if (-not $hasCommits) {
        $commitOut = git commit -m "Initial vault setup ($(Get-Date -Format yyyy-MM-dd))" 2>&1
        if ($LASTEXITCODE -eq 0) {
            OK "Initial commit created (pre-commit hook PASS)"
        } else {
            FAIL "Commit BLOCKED by pre-commit hook or git error:"
            Write-Host $commitOut -ForegroundColor Red
            exit 1
        }
    } else {
        $commitOut = git commit -m "setup-all: sync ($(Get-Date -Format yyyy-MM-dd))" 2>&1
        if ($LASTEXITCODE -eq 0) {
            OK "Sync commit created"
        } else {
            WARN "Sync commit failed (probably nothing to commit). Continuing."
        }
    }
} else {
    OK "No changes to commit"
}

# ============================================================
# Phase 2: GitHub private repo + push
# ============================================================
Section "GitHub remote setup"

if ($SkipGitHub) {
    WARN "Skipping GitHub setup"
} else {
    $existingRemote = git remote get-url origin 2>$null
    if ($existingRemote) {
        OK "Remote 'origin' already set: $existingRemote"
        INFO "Pushing..."
        try {
            git push -u origin main 2>&1 | Out-Null
            OK "Pushed to origin"
        } catch {
            WARN "Push failed (probably nothing new). Continuing."
        }
    } else {
        INFO "Creating private GitHub repo: $RepoName"
        try {
            gh repo create $RepoName --private --source=. --remote=origin --push --description "Personal Obsidian vault (private)" 2>&1 | Out-Null
            OK "Repo created and pushed: gh:$RepoName (private)"
            $repoUrl = git remote get-url origin
            OK "URL: $repoUrl"
        } catch {
            FAIL "gh repo create failed: $_"
            WARN "Run manually: gh repo create $RepoName --private --source=. --remote=origin --push"
        }
    }

    # Paranoia: verify repo IS private
    try {
        $visibility = gh repo view $RepoName --json visibility --jq .visibility 2>$null
        if ($visibility -eq "PRIVATE") {
            OK "Verified: repo is PRIVATE"
        } else {
            FAIL "REPO IS NOT PRIVATE! Visibility: $visibility"
            WARN "Fix: gh repo edit $RepoName --visibility private --accept-visibility-change-consequences"
        }
    } catch {
        WARN "Could not verify visibility: $_"
    }
}

# ============================================================
# Phase 3: Task Scheduler - nightly backup
# ============================================================
Section "Task Scheduler nightly backup"

if ($SkipTaskScheduler) {
    WARN "Skipping Task Scheduler"
} else {
    $taskName = "$RepoName Nightly Git Backup"
    $scriptPath = Join-Path $VaultPath "_attachments\sync-setup\nightly-git-backup.ps1"

    if (-not (Test-Path $scriptPath)) {
        FAIL "nightly-git-backup.ps1 not found at $scriptPath"
    } else {
        $existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
        if ($existing) {
            INFO "Removing existing task..."
            Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
        }

        $action = New-ScheduledTaskAction -Execute "powershell.exe" `
            -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`""
        $trigger = New-ScheduledTaskTrigger -Daily -At 3:00am
        $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
            -DontStopIfGoingOnBatteries -StartWhenAvailable

        try {
            Register-ScheduledTask -TaskName $taskName `
                -Action $action -Trigger $trigger -Settings $settings `
                -RunLevel Limited -User $env:USERNAME -Force | Out-Null
            OK "Task registered: '$taskName' (daily 3:00 AM)"
        } catch {
            FAIL "Task registration failed: $_"
            WARN "Run PowerShell as Administrator and retry."
        }
    }
}

# ============================================================
# Phase 4: Final status + next steps
# ============================================================
Section "Done"

Write-Host ""
Write-Host "Vault status:" -ForegroundColor Cyan
Write-Host "  Path:        $VaultPath"
Write-Host "  Git remote:  $(git remote get-url origin 2>$null)"
Write-Host "  Last commit: $(git log -1 --format='%h %s' 2>$null)"
$taskOk = if (Get-ScheduledTask -TaskName "$RepoName Nightly Git Backup" -ErrorAction SilentlyContinue) {'enabled (3:00 AM)'} else {'NOT scheduled'}
Write-Host "  Nightly:     $taskOk"
Write-Host ""

Write-Host "Next steps (manual, GUI/install):" -ForegroundColor Yellow
Write-Host "  1. Install Syncthing on PC:" -ForegroundColor White
Write-Host "     https://syncthing.net/downloads/ (SyncTrayzor)"
Write-Host "     Add folder: $VaultPath (Folder ID: 'myvault')"
Write-Host "     Paste ignore: _attachments\sync-setup\.stignore-desktop"
Write-Host ""
Write-Host "  2. Install Syncthing on Windows server (same)" -ForegroundColor White
Write-Host ""
Write-Host "  3. Install Syncthing-Fork on Android phone:" -ForegroundColor White
Write-Host "     Paste ignore: _attachments\sync-setup\.stignore-mobile"
Write-Host "     Phone gets only project indexes, todos, daily notes (~50KB)"
Write-Host ""
Write-Host "  4. Add phone to ZeroTier network." -ForegroundColor White
Write-Host ""
Write-Host "  5. Install Obsidian Android. Open Syncthing folder as Vault." -ForegroundColor White
Write-Host ""
Write-Host "Security TODO (manual):" -ForegroundColor Yellow
Write-Host "  - Enable 2FA on GitHub: https://github.com/settings/security"
Write-Host "  - Verify BitLocker on C:  manage-bde -status C:"
Write-Host "  - Android: check device encryption (Settings > Security)"
Write-Host ""
Write-Host "Full guide: $VaultPath\SYNC.md" -ForegroundColor Cyan
Write-Host "Security:   $VaultPath\SECURITY.md" -ForegroundColor Cyan
Write-Host ""
