# register-backfill-task.ps1
# Registers Task Scheduler task that runs backfill-all.py
#   - At user logon (computer boot)
#   - Plus every 12 hours while logged in
#
# Run as Admin OR with -User flag in non-admin context.

param(
    [string]$VaultPath = "$env:USERPROFILE\Documents\MyVault",
    [string]$TaskName  = "Agent Vault Backfill"
)

$ErrorActionPreference = "Continue"
$taskName = $TaskName
$scriptPath = Join-Path $VaultPath "_attachments\agent-setup\backfill\backfill-all.py"

if (-not (Test-Path $scriptPath)) {
    Write-Host "[ERR] backfill-all.py not found at $scriptPath" -ForegroundColor Red
    exit 1
}

# Check python
try { $null = python --version } catch {
    Write-Host "[ERR] python not in PATH. Install Python 3.x first." -ForegroundColor Red
    exit 1
}

# Remove existing task if present
$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "[..] Removing existing task..."
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

$action = New-ScheduledTaskAction -Execute "python.exe" -Argument "`"$scriptPath`""

# Trigger 1: at logon
$triggerLogon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME

# Trigger 2: every 12 hours, starting at noon today
$startTime = (Get-Date).Date.AddHours(12)
$triggerDaily = New-ScheduledTaskTrigger -Once -At $startTime -RepetitionInterval (New-TimeSpan -Hours 12)

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 5)

try {
    Register-ScheduledTask -TaskName $taskName `
        -Action $action -Trigger @($triggerLogon, $triggerDaily) `
        -Settings $settings -RunLevel Limited -User $env:USERNAME -Force | Out-Null
    Write-Host "[OK] Task registered: '$taskName'" -ForegroundColor Green
    Write-Host "     Triggers: at logon + every 12h (next: $startTime)"
    Write-Host ""
    Write-Host "Run manually to test:"
    Write-Host "  Start-ScheduledTask -TaskName '$taskName'"
    Write-Host "  Get-Content `"$VaultPath\05_Agents\Traces\.backfill-state.txt`" | Measure-Object -Line"
} catch {
    Write-Host "[ERR] Task registration failed: $_" -ForegroundColor Red
    Write-Host "Run PowerShell as Administrator and retry." -ForegroundColor Yellow
}
