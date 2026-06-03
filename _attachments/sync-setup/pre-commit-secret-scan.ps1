# pre-commit-secret-scan.ps1
# Git pre-commit hook: blocks commit if staged content contains known secret patterns.
# Exit code: 0 = OK to commit, 1 = blocked

$ErrorActionPreference = "Continue"

# Patterns for known secret types
# PRIVATE_KEY_PEM requires BOTH BEGIN and END markers (avoids tutorial false-positives)
$patterns = @(
    @{ Name = "ANTHROPIC_KEY"; Pattern = 'sk-ant-[a-zA-Z0-9\-_]{40,}' }
    @{ Name = "OPENAI_PROJ_KEY"; Pattern = 'sk-proj-[a-zA-Z0-9\-_]{30,}' }
    @{ Name = "OPENAI_KEY"; Pattern = 'sk-[a-zA-Z0-9_\-]{30,}' }
    @{ Name = "GITHUB_TOKEN"; Pattern = 'gh[ops]_[a-zA-Z0-9]{36,}' }
    @{ Name = "GITHUB_PAT"; Pattern = 'github_pat_[a-zA-Z0-9_]{50,}' }
    @{ Name = "SLACK_TOKEN"; Pattern = 'xox[abp]-[0-9a-zA-Z\-]{10,}' }
    @{ Name = "STRIPE_LIVE"; Pattern = 'sk_live_[a-zA-Z0-9]{20,}' }
    @{ Name = "AWS_KEY"; Pattern = 'AKIA[A-Z0-9]{16}' }
    @{ Name = "GOOGLE_API"; Pattern = 'AIza[0-9A-Za-z\-_]{35}' }
    @{ Name = "GITLAB_PAT"; Pattern = 'glpat-[a-zA-Z0-9\-_]{20,}' }
    @{ Name = "SENDGRID"; Pattern = 'SG\.[a-zA-Z0-9\-_]{22}\.[a-zA-Z0-9\-_]{43}' }
    @{ Name = "JWT"; Pattern = 'eyJ[a-zA-Z0-9_\-+/=]{20,}\.eyJ[a-zA-Z0-9_\-+/=]{20,}\.[a-zA-Z0-9_\-+/=]{20,}' }
    @{ Name = "DISCORD_TOKEN"; Pattern = '[MN][A-Za-z\d]{23}\.[\w-]{6}\.[\w-]{27}' }
    @{ Name = "DB_URI_WITH_CREDS"; Pattern = '[a-z][a-z0-9+.\-]*://[^:@/\s]+:[^@/\s]+@[^/\s]+' }
    @{ Name = "PRIVATE_KEY_PEM"; Pattern = '-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]{100,}?-----END [A-Z ]*PRIVATE KEY-----' }
)

# Files to skip: ONLY the scanner's own files (which legitimately contain secret
# regexes + a test placeholder) and git internals. Deliberately narrow so a real
# secret pasted anywhere else (incl. SECURITY.md or other sync-setup files) is caught.
$excludePatterns = @(
    'pre-commit-secret-scan\.(ps1|sh)$',
    'install-pre-commit\.ps1$',
    '\.git[\\/]'
)

# Get list of staged files
$staged = git diff --cached --name-only --diff-filter=ACMR

if (-not $staged) {
    Write-Host "[pre-commit] No staged files. OK." -ForegroundColor Green
    exit 0
}

$found = @()
$scanned = 0
$skipped = 0

foreach ($file in $staged) {
    # Check exclusions
    $excluded = $false
    foreach ($p in $excludePatterns) {
        if ($file -match $p) { $excluded = $true; break }
    }
    if ($excluded) { $skipped++; continue }

    # Use -LiteralPath for UTF-8 filenames (Slovenian, etc.)
    try {
        if (-not (Test-Path -LiteralPath $file)) { continue }
        $info = Get-Item -LiteralPath $file -ErrorAction Stop
    } catch { continue }

    if ($info.Length -gt 10MB) {
        Write-Host "[pre-commit] WARNING: '$file' is >10MB and was NOT scanned. Verify it has no secrets." -ForegroundColor Yellow
        $skipped++
        continue
    }

    try {
        $content = Get-Content -LiteralPath $file -Raw -ErrorAction Stop
    } catch { continue }
    if (-not $content) { continue }

    $scanned++

    foreach ($p in $patterns) {
        $regexMatches = [regex]::Matches($content, $p.Pattern)
        foreach ($m in $regexMatches) {
            # Skip if already REDACTED placeholder context (look at surrounding 30 chars)
            $start = [Math]::Max(0, $m.Index - 30)
            $len = [Math]::Min(60, $content.Length - $start)
            $context = $content.Substring($start, $len)
            if ($context -match "REDACTED") { continue }
            $found += [PSCustomObject]@{
                File = $file
                Type = $p.Name
                Match = $m.Value.Substring(0, [Math]::Min(40, $m.Value.Length))
            }
        }
    }
}

Write-Host "[pre-commit] Scanned $scanned files, skipped $skipped (scanner files / >10MB). Best-effort; bypassable with --no-verify." -ForegroundColor DarkGray

if ($found.Count -eq 0) {
    Write-Host "[pre-commit] Secret scan PASS." -ForegroundColor Green
    exit 0
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Red
Write-Host "  COMMIT BLOCKED - potential secret detected" -ForegroundColor Red
Write-Host "============================================================" -ForegroundColor Red
Write-Host ""
foreach ($f in $found) {
    Write-Host "  [$($f.Type)] $($f.File)" -ForegroundColor Yellow
    Write-Host "      Match: $($f.Match)..." -ForegroundColor DarkYellow
}
Write-Host ""
Write-Host "What to do:" -ForegroundColor Cyan
Write-Host "  1. Remove secret from file (replace with <REDACTED:TYPE>)"
Write-Host "  2. Stage fix: git add <file>"
Write-Host "  3. Retry: git commit"
Write-Host ""
Write-Host "If FALSE POSITIVE (e.g. test placeholder), bypass with:"
Write-Host "  git commit --no-verify -m '...'" -ForegroundColor DarkGray
Write-Host ""

exit 1
