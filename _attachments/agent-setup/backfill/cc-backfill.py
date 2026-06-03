"""Claude Code past transcript importer.

Scans ~/.claude/projects/*/[uuid].jsonl and writes one trace per session
to <vault>/05_Agents/Traces/cc-backfill/.

Run on your machine (where ~/.claude lives):
    python3 _attachments/agent-setup/backfill/cc-backfill.py

Configuration via environment variable:
  VAULT_PATH   Path to your vault root. Default: ~/Documents/MyVault

Projects are auto-detected by scanning 01_Projects/*/ folder names in the
vault. A project matches a session when its (lowercased) folder name appears
in the working directory path or in the session text.
"""
import json, os, re, sys, glob
from pathlib import Path

VAULT_DIR = Path(os.environ.get("VAULT_PATH", str(Path.home() / "Documents" / "MyVault")))
VAULT_TRACES = VAULT_DIR / "05_Agents" / "Traces" / "cc-backfill"
CC_PROJECTS = Path.home() / ".claude" / "projects"


def discover_projects(vault_dir):
    """Auto-detect projects by scanning 01_Projects/*/ folder names.

    Returns a dict mapping each project folder name to a list of lowercase
    keyword(s) used to match it. By default the only keyword is the project's
    own folder name (lowercased)."""
    projects = {}
    projects_root = vault_dir / "01_Projects"
    if not projects_root.is_dir():
        return projects
    for entry in sorted(projects_root.iterdir()):
        if entry.name.startswith(".") or entry.name.startswith("_"):
            continue
        if not entry.is_dir():
            continue
        projects[entry.name] = [entry.name.lower()]
    return projects


PROJECT_KEYWORDS = discover_projects(VAULT_DIR)

def slugify(s):
    s = (s or "untitled").lower().strip()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"\s+", "-", s)
    return re.sub(r"-+", "-", s).strip("-")[:50] or "untitled"

def detect_project(text_lower, cwd):
    # CWD-based first (most reliable)
    cwd_lower = (cwd or "").lower().replace("\\", "/")
    for project, kws in PROJECT_KEYWORDS.items():
        if project.lower() in cwd_lower: return project
    # Content-based
    for project, kws in PROJECT_KEYWORDS.items():
        for kw in kws:
            if kw in text_lower: return project
    return None

def parse_transcript(jsonl_path):
    """Parse one Claude Code JSONL session transcript."""
    messages = []
    try:
        with open(jsonl_path, encoding="utf-8") as fp:
            for line in fp:
                line = line.strip()
                if not line: continue
                try: messages.append(json.loads(line))
                except: continue
    except Exception as e:
        print(f"  ERR reading {jsonl_path}: {e}", file=sys.stderr)
        return None
    return messages

def msg_text(m):
    # Handle different transcript schemas
    if not m: return ""
    msg = m.get("message", m)
    content = msg.get("content")
    if isinstance(content, str): return content
    if isinstance(content, list):
        out = []
        for b in content:
            if isinstance(b, dict) and b.get("type") == "text":
                out.append(b.get("text", ""))
        return "\n".join(out)
    return ""

def summarize(messages):
    first_user = ""
    last_asst = ""
    tool_counts = {}
    model = ""
    timestamp = None
    for m in messages:
        msg = m.get("message", m)
        role = msg.get("role")
        if msg.get("model"): model = msg["model"]
        if m.get("timestamp") and not timestamp: timestamp = m["timestamp"]
        if role == "user" and not first_user:
            first_user = msg_text(m)[:1000]
        if role == "assistant":
            t = msg_text(m)
            if t: last_asst = t[:1500]
            content = msg.get("content", [])
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        name = b.get("name", "?")
                        tool_counts[name] = tool_counts.get(name, 0) + 1
    return first_user, last_asst, tool_counts, model, timestamp

def main():
    if not CC_PROJECTS.exists():
        print(f"ERROR: {CC_PROJECTS} not found. Are you on the right machine?")
        sys.exit(1)

    VAULT_TRACES.mkdir(parents=True, exist_ok=True)

    written = 0
    skipped = 0
    for project_dir in CC_PROJECTS.iterdir():
        if not project_dir.is_dir(): continue
        # Decode project dir name back to path (Claude Code encodes paths as folder names)
        encoded_cwd = project_dir.name.replace("-", "/")  # rough decode
        for jsonl in project_dir.glob("*.jsonl"):
            session_id = jsonl.stem
            messages = parse_transcript(jsonl)
            if not messages or len(messages) < 2:
                skipped += 1
                continue
            first_user, last_asst, tool_counts, model, ts = summarize(messages)
            if not first_user:
                skipped += 1
                continue

            # Date from timestamp or file mtime
            try:
                if ts:
                    from datetime import datetime
                    date = datetime.fromisoformat(ts.replace("Z", "+00:00")).strftime("%Y-%m-%d")
                else:
                    raise Exception
            except:
                from datetime import datetime
                date = datetime.fromtimestamp(jsonl.stat().st_mtime).strftime("%Y-%m-%d")

            slug = slugify(first_user.split("\n")[0])
            sid_short = session_id.replace("-", "")[:8]

            # Detect project
            all_text = (first_user + " " + last_asst).lower()
            project = detect_project(all_text, encoded_cwd)
            project_link = f'"[[01_Projects/{project}/index]]"' if project else ""

            fname = f"cc_{date}_{sid_short}_{slug}.md"
            target = VAULT_TRACES / fname

            tool_summary = "\n".join(f"- {n}: {c}" for n, c in sorted(tool_counts.items(), key=lambda x: -x[1]))

            fm = f"""---
tags: [agent-trace, claude-code, backfill]
source: cc-backfill
date: {date}
session: {session_id}
agent: claude-code
model: {model or 'unknown'}
cwd: {encoded_cwd}
message-count: {len(messages)}
project: {project_link or ''}
status: completed
---

# Trace: {first_user.split(chr(10))[0][:100]}

**CC session:** `{session_id}`
**Date:** {date}
{f'**Project:** [[01_Projects/{project}/index|{project}]]' if project else ''}

## Prompt

```
{first_user[:2000]}
```

## Final response (clip)

{last_asst[:2000]}

## Tool calls

{tool_summary or '_(none)_'}

## Stats

- Messages: {len(messages)}
- Unique tools: {len(tool_counts)}
- Total tool calls: {sum(tool_counts.values())}

---
_Backfilled from {jsonl}_
"""
            with open(target, "w", encoding="utf-8") as fp:
                fp.write(fm)
            written += 1
            if written % 10 == 0:
                print(f"  ...{written} written")

    print(f"\n[OK] Wrote {written} traces to {VAULT_TRACES}")
    print(f"     Skipped {skipped} (empty/short)")

if __name__ == "__main__":
    main()
