---
tags: [meta, persistent-memory, agent-protocol]
status: active
created: YYYY-MM-DD
---

> This is an EXAMPLE of a filled-in root memory file. Copy to CLAUDE.md and replace with your own projects.

# MyVault: Persistent Memory Protocol

Read this first. Treat it as your persistent memory.

## What is this Vault?

MyVault is your personal knowledge operating system — a PARA-structured Obsidian Vault spanning your active projects, areas of responsibility, archived work, agent traces, and reference material. It serves as both a long-term reference and a working memory layer for agents collaborating on your work.

## Persistent Memory Protocol for Agents

Follow this pattern when working on any project in the vault:

1. **Before work:** Read the project's `01_Projects/<Project>/CLAUDE.md` (roadmap, status, external links, agent protocol).
2. **Context check:** Grep `05_Agents/Traces/` for recent traces about that project (check the last 1–3 to understand what's been done).
3. **Do the work:** Execute the task, make decisions, write/update files.
4. **After:** Append decisions and changes to the project's `CLAUDE.md`, then write a fresh trace in `05_Agents/Traces/` with format `YYYY-MM-DD_<sessionid-short>_<slug>.md`.

## Folder Map

```
00_Inbox/                All new items land here, triage later
01_Projects/             Active projects (see below)
02_Areas/                Standing responsibilities (Content, Marketing, etc.)
03_Resources/            Reference: Ideas, People
04_Archive/              Completed work
05_Agents/
  Traces/                Agent run logs
  Outputs/               Deliverables from agents
  Prompts/               Reusable prompts
06_Daily/                Daily notes (YYYY-MM-DD.md)
07_Meetings/             Meeting notes
08_Knowledge/
  chatgpt/               Imported chat history by project (optional)
  MOCs/                  Master-of-Content indexes (cluster-level briefs)
99_Templates/            Templates for all above
_attachments/            Images, PDFs, scripts
HOME.md                  Dashboard — your start point
```

## Active Projects (with cluster)

Replace these with your own. A few examples:

1. **Acme-Website** — Active Clients (Client A, marketing site redesign)
2. **Mobile-App** — Products (App Store launch, growth funnel)
3. **Client-Onboarding** — Active Clients (Process and templates)

## Master-of-Content Indexes

Group related projects into clusters so agents get cross-project context. Examples:

- **Active-Clients:** Acme-Website, Client-Onboarding
- **Products:** Mobile-App
- **Content-Brand:** Social media strategy

## Knowledge & History

- **Chat history:** `08_Knowledge/chatgpt/<Project>/` — organized by project (optional import)
- **Agent traces:** `05_Agents/Traces/` — named `YYYY-MM-DD_<sessionid-short>_<slug>.md`

## Key Files

- `START_HERE.md` — Onboarding guide
- `AGENT_INSTRUCTIONS.md` — Detailed trace-writing protocol
- `_attachments/skills/agent-vault/SKILL.md` — Full agent skill reference

---

When you start a Claude Code session anywhere under the vault, this file auto-loads. Use it as your high-level compass before diving into project-specific work.
