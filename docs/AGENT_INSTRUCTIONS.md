---
tags: [meta, agents, protocol]
---

# 🤖 Agent Instructions — Trace Protocol

**For every AI agent that works in this Vault** — Claude Code, OpenAI Codex CLI, GitHub Copilot, or any custom script.

Main goal: everything an agent does must leave a **trace** in `05_Agents/Traces/` that you can review later.

---

## 📋 Protocol (for agents reading this)

### 1. At the start of a task

Create a new file in `05_Agents/Traces/` named:

```
YYYY-MM-DD_<sessionid-short>_<short-task-slug>.md
```

Example: `2026-01-01_a1b2c3_notion-import.md`

Use the template at `99_Templates/agent-trace-template.md`.

### 2. During work

Append to the trace file as you go:
- The steps you take
- Tool calls (name, short purpose)
- Important decisions and observations

### 3. At the end

Update the frontmatter `status: completed | failed | partial`. Link any outputs.

### 4. Links

- If you're working on a specific project → the trace links `[[01_Projects/X/index]]`
- If you produce a deliverable → move it to `05_Agents/Outputs/` and link it from the trace

---

## 🔧 What applies to which agent

| Agent | How it logs |
|-------|---------------|
| **Claude Code (CLI)** | Automatically via a `SessionEnd` hook. Setup: `_attachments/agent-setup/INSTALL.md` |
| **Claude Code (editor extension)** | The same hook as the CLI (shared binary). One install covers both. |
| **OpenAI Codex CLI** | **Manually** — the agent reads this document and follows the protocol. See the "Backfill prompt" below. |
| **GitHub Copilot** | **Manually** — same as Codex; paste the protocol or reference this file. |
| **Custom scripts** | See `_attachments/agent-setup/hooks/write-trace.js` for reference. You can reuse it. |

---

## 💬 Stock prompt for any agent

When you start a new session with an agent that doesn't have a hook (Codex, Copilot, or any chat-based agent), paste this at the start (or pin it in custom instructions):

```
Before any task:
1. Read AGENT_INSTRUCTIONS.md in this vault.
2. Create a trace file in 05_Agents/Traces/ named
   YYYY-MM-DD_<sessionid-short>_<slug>.md, using the template
   99_Templates/agent-trace-template.md.
3. As you work, keep updating the steps and tool calls.
4. At the end, set status to "completed" and link the final output.
5. If you're working on an existing project (01_Projects/X), link back to its index.
```

## 📊 Activity overview

`HOME.md` has a Dataview query for the latest agent runs. See also:

```dataview
TABLE agent, model, status, cwd, project
FROM "05_Agents/Traces"
WHERE file.name != "README"
SORT file.ctime DESC
LIMIT 30
```

---

## 🛡️ Healthy tracing rules

- **Never delete traces.** Move them to Archive if they become irrelevant.
- **Don't duplicate outputs in traces.** A trace is a record. The output is a deliverable in `05_Agents/Outputs/`. The trace just links to it.
- **No secrets in traces.** If a prompt contained an API key or password, redact it as `<REDACTED>` before writing.
