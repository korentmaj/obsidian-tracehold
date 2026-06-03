---
tags: [meta, sync, setup]
---

# Sync Setup — Files

Everything you need for multi-device sync.

## Files

| File | Purpose |
|------|---------|
| `setup-all.ps1` | **One-click prod setup**: git init + GitHub repo + nightly task |
| `.stignore-desktop` | Syncthing ignore for PC + Windows server (full vault) |
| `.stignore-mobile` | Syncthing ignore for phone (lean ~50KB subset) |
| `nightly-git-backup.ps1` | Auto-commit + push (called by Task Scheduler) |
| `README.md` | this document |

## One-command setup

PowerShell **as Administrator**, on your PC:

```powershell
cd $HOME\Documents\MyVault\_attachments\sync-setup
.\setup-all.ps1
```

The script does, automatically:
1. `git init` in your vault path (default `$HOME\Documents\MyVault`)
2. `gh repo create <RepoName> --private` (uses your gh CLI auth)
3. Push to a private GitHub repo
4. Register a nightly Task Scheduler task (3:00 AM)

Idempotent — safe to run multiple times.

### Flags

```powershell
.\setup-all.ps1 -SkipGitHub                 # Only git init + task, no GitHub
.\setup-all.ps1 -SkipTaskScheduler          # No nightly task
.\setup-all.ps1 -RepoName "MyVault"         # Custom repo name
.\setup-all.ps1 -VaultPath "D:\Vault"       # Custom vault location
.\setup-all.ps1 -GitName "Jane Doe" -GitEmail "jane@example.com"
```

Git identity (`-GitName` / `-GitEmail`) defaults to your existing global git
config. If you have not set one, pass the parameters or run
`git config --global user.name` / `user.email` first.

## Phone setup (manual)

After `setup-all.ps1`:

1. **PC**: install Syncthing → paste `.stignore-desktop`
2. **Windows server**: install Syncthing → paste `.stignore-desktop`
3. **Android**: Syncthing-Fork app → paste `.stignore-mobile` (only ~50 KB syncs)
4. **Obsidian Android**: open the Syncthing folder as your Vault

See [[SYNC]] for details.

## Test the scripts manually

```powershell
& "$HOME\Documents\MyVault\_attachments\sync-setup\nightly-git-backup.ps1"
Get-Content "$HOME\Documents\MyVault\_attachments\sync-setup\backup.log" -Tail 5
```
