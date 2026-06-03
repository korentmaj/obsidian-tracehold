#!/bin/sh
# pre-commit-secret-scan.sh
# Cross-platform (POSIX sh) git pre-commit hook: blocks a commit when STAGED
# content matches known secret patterns. Works on macOS/Linux and on Windows via
# Git Bash (git runs hooks with sh on all platforms).
#
# IMPORTANT: this is a BEST-EFFORT, client-side safety net. It only catches the
# patterns below, and it is bypassable with `git commit --no-verify`. It is NOT a
# guarantee. Never rely on it alone — keep secrets out of the vault.
#
# Exit: 0 = ok to commit, 1 = blocked.
set -u

patterns="ANTHROPIC_KEY:sk-ant-[a-zA-Z0-9_-]{40,}
OPENAI_PROJ_KEY:sk-proj-[a-zA-Z0-9_-]{30,}
OPENAI_KEY:sk-[a-zA-Z0-9_-]{30,}
GITHUB_TOKEN:gh[ops]_[a-zA-Z0-9]{36,}
GITHUB_PAT:github_pat_[a-zA-Z0-9_]{50,}
GITLAB_PAT:glpat-[a-zA-Z0-9_-]{20,}
SLACK_TOKEN:xox[abprs]-[0-9a-zA-Z-]{10,}
STRIPE_LIVE:sk_live_[a-zA-Z0-9]{20,}
AWS_KEY:AKIA[A-Z0-9]{16}
GOOGLE_API:AIza[0-9A-Za-z_-]{35}
SENDGRID:SG\.[a-zA-Z0-9_-]{22}\.[a-zA-Z0-9_-]{43}
JWT:eyJ[a-zA-Z0-9_/+-]{20,}\.eyJ[a-zA-Z0-9_/+-]{20,}\.[a-zA-Z0-9_/+-]{20,}
DB_URI:[a-z][a-z0-9+.-]*://[^:@/ ]+:[^@/ ]+@[^/ ]+
PEM_PRIVATE_KEY:-----BEGIN [A-Z ]*PRIVATE KEY-----"

staged=$(git diff --cached --name-only --diff-filter=ACMR)
if [ -z "$staged" ]; then
  echo "[pre-commit] No staged files. OK."
  exit 0
fi

report=$(mktemp 2>/dev/null || echo "${TMPDIR:-/tmp}/precommit.$$")
: > "$report"

OLDIFS=$IFS
IFS='
'
for file in $staged; do
  case "$file" in
    *pre-commit-secret-scan.*|*install-pre-commit.ps1|.git/*) continue ;;
  esac
  # Read the STAGED blob (not the working tree) so partial staging is honored.
  blob=$(git show ":$file" 2>/dev/null) || continue
  [ -n "$blob" ] || continue
  echo "$patterns" | while IFS=: read -r name regex; do
    [ -z "${name:-}" ] && continue
    hits=$(printf '%s\n' "$blob" | grep -Ein "$regex" 2>/dev/null | grep -iv 'REDACTED' | head -3)
    if [ -n "$hits" ]; then
      {
        echo "  [$name] $file"
        printf '%s\n' "$hits" | sed 's/^/      /'
      } >> "$report"
    fi
  done
done
IFS=$OLDIFS

if [ -s "$report" ]; then
  echo ""
  echo "============================================================"
  echo "  COMMIT BLOCKED - potential secret detected"
  echo "============================================================"
  cat "$report"
  rm -f "$report"
  echo ""
  echo "Fix: remove the secret (or replace with <REDACTED:TYPE>), re-stage, recommit."
  echo "False positive? Bypass with: git commit --no-verify"
  exit 1
fi

rm -f "$report"
echo "[pre-commit] Secret scan PASS (best-effort)."
exit 0
