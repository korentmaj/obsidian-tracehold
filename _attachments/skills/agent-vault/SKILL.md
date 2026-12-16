---
name: agent-vault
description: Search, read, and write to your personal Obsidian Vault. Use this skill when an agent needs to find existing knowledge in the vault, add new notes following the vault conventions, or update project indexes. Set the vault location to wherever you keep it (e.g. ~/Documents/MyVault).
---

# Agent Vault Skill

You have access to a personal Obsidian Vault — a PARA-structured knowledge base with projects, optional chat history, ideas, and agent trace logs.

## Vault location

Set this to wherever you keep your vault. The examples below assume a folder named `MyVault`:

- **Windows:** `%USERPROFILE%\Documents\MyVault`
- **Unix-style (WSL/Mac):** `~/Documents/MyVault`

## Structure

```
00_Inbox/             Triage area - everything new lands here, sort later
01_Projects/          Active projects with a deadline: Acme-Website, Mobile-App, ...
02_Areas/             Ongoing responsibilities: Content, Marketing, ...
03_Resources/         Reference: Ideas/, People/
04_Archive/           Done: completed projects and notes
05_Agents/            Where agents write traces
  Traces/             Each run = 1 .md file
  Outputs/            Agent deliverables
  Prompts/            Reusable prompts
06_Daily/             Daily notes (YYYY-MM-DD.md)
07_Meetings/          Meeting notes
08_Knowledge/         Long-term knowledge + optional chatgpt/ import
99_Templates/         Templates for all of the above
_attachments/         Images, PDFs, scripts (chat import, setup, skills)
HOME.md               Dashboard - your start point
START_HERE.md         Onboarding
AGENT_INSTRUCTIONS.md Protocol for writing traces
```

## Conventions

### Frontmatter

Every file has a YAML frontmatter with relevant fields. Standard:
```yaml
---
tags: [<category>, <project>]
status: active | completed | dropped
created: YYYY-MM-DD
---
```

### Linking

- **Wikilinks:** `[[01_Projects/Acme-Website/index]]` or `[[01_Projects/Acme-Website/index|Acme Website]]`
- **Attachments:** in `_attachments/`, reference relatively
- **Never use full host paths** inside file contents

### File names

- Projects: kebab-case, e.g. `Acme-Website`, `Mobile-App`
- Daily notes: `YYYY-MM-DD.md`
- Meetings: `YYYY-MM-DD_<short-name>.md`
- Agent traces: `YYYY-MM-DD_<sessionid-short>_<slug>.md`

## Workflows

### Search the vault

If the `agent-vault` MCP server is connected, use `search_vault`, `read_note` and `recent_traces` first. Otherwise:

```bash
# Find files by pattern
find ~/Documents/MyVault -name "*.md" -path "*Acme-Website*"

# Grep content (use ripgrep or grep)
grep -r "Client A" ~/Documents/MyVault --include="*.md"

# Find by tag
grep -rl "tag:.*decision" ~/Documents/MyVault --include="*.md"

# Find by date
find ~/Documents/MyVault -name "*.md" -newer some-reference-file
```

In Claude Code: use `Read`, `Grep`, `Glob` tools directly.

### Find what's relevant for a project

1. Look at project index: `01_Projects/<Project>/index.md`
2. Search chat history (if imported): `08_Knowledge/chatgpt/<Project>/`
3. Backlinks (Obsidian shows automatically; via CLI use grep)

### Add a new note

1. Determine bucket (Inbox if unsure, else relevant folder)
2. Use appropriate template from `99_Templates/`
3. Add frontmatter with tags, status, dates
4. Link to related notes via `[[...]]`

### Add an agent trace

Follow `AGENT_INSTRUCTIONS.md`:
1. Create file in `05_Agents/Traces/` with format `YYYY-MM-DD_<sessionid-short>_<slug>.md`
2. Use template `99_Templates/agent-trace-template.md`
3. Link to project if applicable
4. Mark `status: completed` on finish

### Update project index

When you do meaningful work on a project:
1. Open `01_Projects/<Project>/index.md`
2. Update task checkboxes if any are done
3. Add a brief note in "Notes" section if a decision was made
4. Save

## Example projects

Replace with your own. A few examples to illustrate the format:

| Project | Status | Key context |
|---------|--------|-------------|
| Acme-Website | active | Client A, marketing site redesign |
| Mobile-App | active | App Store launch, growth funnel |
| Client-Onboarding | active | Process and templates |

## Tags vocabulary

A stable tag set used across the vault:
- `project, <project-name>, ...` (project tags)
- `chatgpt, tier-a, archive, stub` (chat import)
- `agent-trace, claude-code` (traces)
- `idea, parked, exploring, promoted` (ideas backlog)
- `daily, meeting` (time-based notes)
- `meta, home, dashboard` (system notes)
- `person, colleague, client, partner` (people)

## Common gotchas

- **Don't** create new folders without a strong reason — the PARA structure is intentional
- **Don't** modify `.obsidian/` configs unless asked
- **Don't** delete files; move to `04_Archive/` instead
- **Always** add frontmatter to new files (even minimal)
- **Always** use wiki-link syntax (`[[X]]`), not markdown links (`[X](X)`) — the vault setting prefers wiki-links

## Persistent memory pattern (READ FIRST when working on any project)

Each project has its own `CLAUDE.md` file at `01_Projects/<Project>/CLAUDE.md` containing:
- Tagline and cluster assignment
- Current roadmap and status
- "Done" list (recent completions)
- External paths (repos, dashboards, third-party tools)
- Agent protocol section (how agents should approach this project)

**Follow this 4-step pattern when starting work on any project:**

1. **Read project context:** Open `01_Projects/<Project>/CLAUDE.md` and review roadmap, status, and external links.
2. **Check recent traces:** Grep `05_Agents/Traces/` for that project name to find the last 1–3 agent runs. Read them to understand what's been done and any open blockers.
3. **Do the work:** Execute tasks, make decisions, update relevant files in the project folder.
4. **Persist learnings:** Append key decisions and changes back to `01_Projects/<Project>/CLAUDE.md`, then write a fresh agent trace in `05_Agents/Traces/` with the filename format `YYYY-MM-DD_<sessionid-short>_<slug>.md` (e.g., `2026-05-29_a1b2c3_mobile-app-appstore-review.md`).

**Trace naming:** Use `YYYY-MM-DD_<sessionid-short>_<slug>.md` where `<slug>` is a brief kebab-case description of what was done (e.g., `client-contact-outreach`, `mobile-app-pricing-model`). Include the project name, decision made, or task completed in the slug.

**Example workflow:**
- Working on Mobile-App → Read `01_Projects/Mobile-App/CLAUDE.md`
- Grep `05_Agents/Traces/` for "Mobile-App" to see the past 1–3 runs
- Do your work (update roadmap, add designs, submit to App Store, etc.)
- Append to `01_Projects/Mobile-App/CLAUDE.md`: new status, blockers, next steps
- Write `05_Agents/Traces/2026-05-29_a1b2c3_mobile-app-appstore-submission.md` with what you did

This pattern keeps the vault aligned, prevents duplicate effort, and builds a searchable history of decisions.

## Backup status

The vault should be under git in `<vault>/.git`. Check with:
```bash
cd ~/Documents/MyVault && git status
```

If not a git repo, see `CONFIG.md` for setup.
