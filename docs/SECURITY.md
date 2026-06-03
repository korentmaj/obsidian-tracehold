---
tags: [meta, security]
---

# Security — threat model & architecture

> A knowledge vault can hold sensitive things: client details, finances, ideas, and AI chat logs
> that sometimes contain real-world secrets. This document describes **what to protect, from whom,
> and how**. Adapt it to your own situation.

## Threat model

| Actor | Vector | Likelihood | Impact |
|-------|--------|------------|--------|
| Random scanner | Internet scan | High | Low (no public surface if repo is private) |
| Targeted attacker | Phishing / malware on your PC | Med | High |
| Physical intruder | Access to your computer/server | Low | High |
| Git host breach | Provider compromise | Low | Med |
| Account compromise | Credential leak | Med | High |
| Lost / stolen phone | Physical loss | Med | Med (if phone holds only a lean subset) |

**What you're defending:** client/contact data, financial info, intellectual property (ideas,
playbooks, prompts), credentials accidentally captured in chat logs, and personal notes.

## Layered defense

```
Layer 1 — Devices
  • Full-disk encryption (BitLocker / FileVault / LUKS)
  • Lock screen + strong password
  • Never put the vault on a shared/public computer

Layer 2 — Sync (if you sync across devices)
  • Use TLS-encrypted sync (e.g. Syncthing) over a private mesh VPN (ZeroTier / Tailscale)
  • Per-device auth tokens, never shared
  • LAN-only or mesh-only — no public exposure

Layer 3 — Git backup
  • PRIVATE repo (verify: gh repo view --json visibility)
  • 2FA on the git host account
  • Pre-commit hook scans staged content for common secret patterns (best-effort)
  • Keep secrets out of notes; store a reference instead (the scanner is a net, not a guarantee)

Layer 4 — Mobile (optional)
  • Sync only a lean subset (project indexes, todos, daily notes)
  • Exclude credentials/keys via sync ignore rules
  • Device encryption + lock screen on
```

## Setup the security pipeline

### 1. Pre-commit secret-scan hook

```powershell
# Windows (installs the hook + both scanner scripts into .git/hooks)
.\_attachments\sync-setup\install-pre-commit.ps1 -VaultPath (Get-Location)
```
```bash
# macOS / Linux (or Windows Git Bash): install the portable scanner as the hook
cp _attachments/sync-setup/pre-commit-secret-scan.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
# (setup.sh can do this for you when you opt into git.)
```
After this, each `git commit` scans staged content for the known secret patterns.

> **This is a best-effort, client-side safety net** — it only catches the listed
> patterns, skips files >10 MB (with a warning), and is bypassable with
> `git commit --no-verify`. It is **not** a guarantee. Keep secrets out of the vault.

### 2. Verify your repo is private

```bash
gh repo view <your-repo> --json visibility   # expect: { "visibility": "PRIVATE" }
# If it's public:
gh repo edit <your-repo> --visibility private --accept-visibility-change-consequences
```

### 3. Turn on 2FA on your git host

Without it, your entire backup is exposed if your account credentials leak.

### 4. Verify full-disk encryption

- Windows: `manage-bde -status C:` → "Protection On"
- macOS: System Settings → Privacy & Security → FileVault → On
- Linux: confirm LUKS on the relevant volume

## Incident response

**Suspected leak / compromise:**
1. Rotate all passwords and keys referenced in the vault.
2. If a secret was committed, scrub it from history (e.g. `git filter-repo`) and force-push.
3. Disconnect compromised devices from sync.
4. Audit recent commits: `git log --since="X days ago"`.
5. Review your git host's security/audit log.

**Lost phone:** remote-wipe; revoke the phone's device ID from sync and from your mesh VPN.

**Stolen computer:** disk encryption protects data at rest; still rotate credentials for your
git host, AI tools, and any sync service.

## Quarterly review checklist

- [ ] Re-run the secret scan across the vault
- [ ] Rotate API keys that appear (as references) in notes
- [ ] Confirm the repo is still PRIVATE
- [ ] Prune sync device lists
- [ ] Update Obsidian, sync tools, and the `gh` CLI

## Best practices for future notes

**Never write into the vault:** full API keys/tokens, passwords, full card numbers, national IDs.

**Do instead:**
- ✅ "API key for X is in 1Password → entry name" (a reference, not the value)
- ✅ Public keys (SSH) are fine
- ✅ Test/dummy values (e.g. Stripe's `4242 4242 4242 4242`) are fine
- ✅ Domain names / URLs without embedded credentials
