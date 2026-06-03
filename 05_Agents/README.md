---
tags: [meta, agents]
---

# 🤖 Agents

**Purpose:** Everything your AI agents do for you is logged here. You see every step, every output, every decision.

## Structure

```
05_Agents/
  Traces/      ← each agent run = 1 .md file with a timestamp
  Outputs/     ← final deliverables the agent creates
  Prompts/     ← reusable prompts you give to agents
```

## Trace file convention

Each trace file is named:
```
YYYY-MM-DD_<sessionid-short>_<slug>.md
```

Example: `2026-05-18_a1b2c3_notion-import-research.md`

## Template

See `99_Templates/agent-trace-template.md`.

## Links

Every trace should link back to its project in `01_Projects/[[ProjectName/index]]` so everything stays connected.

## Why a separate layer?

- **Auditing:** you can always check what an agent did
- **Reusability:** save good prompts in `Prompts/`
- **Learning:** seeing what worked and what didn't makes you better at delegating
- **Continuity:** another agent (Claude Code / Codex / Copilot) can pick up the work because it has full context
