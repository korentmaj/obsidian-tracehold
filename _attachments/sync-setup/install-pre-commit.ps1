# install-pre-commit.ps1
# Install the pre-commit secret scanner as a git hook.
# Run from your vault root.

param(
    [string]$VaultPath = (Get-Location).Path
)

Set-Location $VaultPath

if (-not (Test-Path ".git")) {
    Write-Host "[ERR] Not a git repo. Run setup-all.ps1 first." -ForegroundColor Red
    exit 1
}

$hooksDir = ".git\hooks"
if (-not (Test-Path $hooksDir)) {
    New-Item -ItemType Directory -Path $hooksDir | Out-Null
}

# Hook entry point - git calls .git/hooks/pre-commit (no extension) via sh.
# Prefer the native PowerShell scanner on Windows; fall back to the portable sh
# scanner everywhere else (and if powershell.exe is not on PATH).
$hookDirAbs = (Resolve-Path $hooksDir).Path -replace '\\','/'
$hookEntry = @"
#!/bin/sh
# Auto-installed by vault setup
DIR="`$(dirname "`$0")"
if command -v powershell.exe >/dev/null 2>&1 && [ -f "`$DIR/pre-commit-secret-scan.ps1" ]; then
  exec powershell.exe -NoProfile -ExecutionPolicy Bypass -File "`$DIR/pre-commit-secret-scan.ps1"
fi
exec sh "`$DIR/pre-commit-secret-scan.sh"
"@

$hookEntryPath = Join-Path $hooksDir "pre-commit"
$hookEntry | Out-File -FilePath $hookEntryPath -Encoding ASCII -NoNewline

# Copy BOTH scanners next to the hook so either platform works.
Copy-Item (Join-Path $VaultPath "_attachments\sync-setup\pre-commit-secret-scan.ps1") (Join-Path $hooksDir "pre-commit-secret-scan.ps1") -Force
Copy-Item (Join-Path $VaultPath "_attachments\sync-setup\pre-commit-secret-scan.sh")  (Join-Path $hooksDir "pre-commit-secret-scan.sh")  -Force

Write-Host "[OK] Pre-commit hook installed:" -ForegroundColor Green
Write-Host "     $hookEntryPath"
Write-Host "     $scanTarget"
Write-Host ""
Write-Host "Test it manually:" -ForegroundColor Cyan
Write-Host "  echo 'sk-proj-test123testtest123testtest123testtest' > test-secret.md"
Write-Host "  git add test-secret.md"
Write-Host "  git commit -m 'test'   # should BLOCK"
Write-Host "  rm test-secret.md      # cleanup"
