# nightly-git-backup.ps1
# Run nightly via Task Scheduler. Commits + pushes only if there are changes.
# Logs to _attachments/sync-setup/backup.log

param(
    [string]$VaultPath = "$env:USERPROFILE\Documents\MyVault"
)

$ErrorActionPreference = "Continue"
$logFile = Join-Path $VaultPath "_attachments\sync-setup\backup.log"
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

function Write-Log {
    param([string]$Message)
    "$timestamp | $Message" | Out-File -FilePath $logFile -Append -Encoding utf8
}

if (-not (Test-Path $VaultPath)) {
    Write-Log "ERROR: Vault path not found: $VaultPath"
    exit 1
}
Set-Location $VaultPath

if (-not (Test-Path ".git")) {
    Write-Log "ERROR: Not a git repository. Run setup-all.ps1 first."
    exit 1
}

$status = git status --porcelain 2>&1
if (-not $status) {
    Write-Log "No changes. Skipping commit."
    exit 0
}

$changeCount = ($status | Measure-Object -Line).Lines
Write-Log "Found $changeCount changed/new files."

git add . 2>&1 | Out-Null

$commitMsg = "auto: nightly backup $(Get-Date -Format 'yyyy-MM-dd')"
$commitOut = git commit -m $commitMsg 2>&1
Write-Log "Commit: $commitOut"

$pushOut = git push 2>&1
Write-Log "Push: $pushOut"

Write-Log "Done."
exit 0
