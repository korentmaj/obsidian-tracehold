"""Incremental backfill: Claude Code + Cowork sessions -> Vault traces.

Run on Windows. Idempotent - skips sessions already imported.
Can be triggered manually OR by Task Scheduler periodically.

Configuration via environment variable:
  VAULT_PATH   Path to your vault root. Default: ~/Documents/MyVault

Projects are auto-detected by scanning 01_Projects/*/ folder names in the
vault. A project matches a session when its (lowercased) folder name appears
in the working directory path or in the session text.
"""
import json, os, re, sys, glob, datetime
from pathlib import Path

VAULT_DIR    = Path(os.environ.get("VAULT_PATH", str(Path.home() / "Documents" / "MyVault")))
VAULT_TRACES = VAULT_DIR / "05_Agents" / "Traces"
CC_PROJECTS  = Path.home() / ".claude" / "projects"
COWORK_BASE  = Path.home() / "AppData" / "Roaming" / "Claude" / "local-agent-mode-sessions"
STATE_FILE   = VAULT_TRACES / ".backfill-state.txt"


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
    cwd_lower = (cwd or "").lower().replace("\\", "/")
    for project in PROJECT_KEYWORDS:
        if project.lower() in cwd_lower: return project
    for project, kws in PROJECT_KEYWORDS.items():
        for kw in kws:
            if kw in text_lower: return project
    return None

def load_state():
    if not STATE_FILE.exists(): return set()
    return set(STATE_FILE.read_text(encoding="utf-8").strip().splitlines())

def save_state(processed):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text("\n".join(sorted(processed)), encoding="utf-8")

def parse_jsonl(path):
    msgs = []
    try:
        with open(path, encoding="utf-8") as fp:
            for line in fp:
                line = line.strip()
                if not line: continue
                try: msgs.append(json.loads(line))
                except: continue
    except: pass
    return msgs

def msg_text(m):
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
    first_user = ""; last_asst = ""; tool_counts = {}; model = ""; ts = None
    for m in messages:
        msg = m.get("message", m)
        role = msg.get("role")
        if msg.get("model"): model = msg["model"]
        if m.get("timestamp") and not ts: ts = m["timestamp"]
        if role == "user" and not first_user:
            first_user = msg_text(m)[:1500]
        if role == "assistant":
            t = msg_text(m)
            if t: last_asst = t[:2000]
            content = msg.get("content", [])
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        n = b.get("name", "?")
                        tool_counts[n] = tool_counts.get(n, 0) + 1
    return first_user, last_asst, tool_counts, model, ts

def write_trace(source, session_id, cwd, first_user, last_asst, tool_counts,
                model, ts, msg_count, target_subdir):
    try:
        date = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).strftime("%Y-%m-%d") if ts else None
    except: date = None
    if not date:
        date = datetime.date.today().isoformat()

    slug = slugify(first_user.split("\n")[0])
    sid_short = re.sub(r"[^a-zA-Z0-9]", "", session_id)[:8]
    project = detect_project((first_user + " " + last_asst).lower(), cwd)
    project_link = f'"[[01_Projects/{project}/index]]"' if project else ""

    target_dir = VAULT_TRACES / target_subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    fname = f"{source}_{date}_{sid_short}_{slug}.md"
    target = target_dir / fname

    tool_summary = "\n".join(f"- {n}: {c}" for n, c in sorted(tool_counts.items(), key=lambda x: -x[1]))

    content = f"""---
tags: [agent-trace, {source}, backfill]
source: {source}-backfill
date: {date}
session: {session_id}
agent: {source}
model: {model or 'unknown'}
cwd: {(cwd or '').replace(chr(92), '/')}
message-count: {msg_count}
project: {project_link}
status: completed
---

# Trace: {first_user.split(chr(10))[0][:100]}

**Session:** `{session_id}`
**Date:** {date}
**Source:** {source}
{f'**Project:** [[01_Projects/{project}/index|{project}]]' if project else ''}

## Prompt

```
{first_user[:2500]}
```

## Final response (clip)

{last_asst[:2500]}

## Tool calls

{tool_summary or '_(none)_'}

## Stats

- Messages: {msg_count}
- Unique tools: {len(tool_counts)}
- Total tool calls: {sum(tool_counts.values())}

---
_Backfilled {datetime.datetime.now().isoformat()}_
"""
    target.write_text(content, encoding="utf-8")

def backfill_cc(processed):
    """Backfill Claude Code transcripts from ~/.claude/projects/"""
    if not CC_PROJECTS.exists():
        print(f"  [skip] {CC_PROJECTS} not found")
        return 0, 0
    new = 0; skip = 0
    for project_dir in CC_PROJECTS.iterdir():
        if not project_dir.is_dir(): continue
        encoded_cwd = project_dir.name.replace("-", "/")
        for jsonl in project_dir.glob("*.jsonl"):
            session_id = f"cc:{jsonl.stem}"
            if session_id in processed:
                skip += 1
                continue
            messages = parse_jsonl(jsonl)
            if not messages or len(messages) < 2:
                skip += 1
                processed.add(session_id)
                continue
            first_user, last_asst, tool_counts, model, ts = summarize(messages)
            if not first_user:
                skip += 1
                processed.add(session_id)
                continue
            write_trace("cc", jsonl.stem, encoded_cwd, first_user, last_asst,
                        tool_counts, model, ts, len(messages), "cc-backfill")
            processed.add(session_id)
            new += 1
    return new, skip

def backfill_cowork(processed):
    """Backfill Cowork session transcripts. Looks for .jsonl-like files in session dirs."""
    if not COWORK_BASE.exists():
        print(f"  [skip] {COWORK_BASE} not found")
        return 0, 0
    new = 0; skip = 0
    # Pattern: <base>/<workspace>/<account>/local_<sid>/[transcript files]
    for workspace_dir in COWORK_BASE.iterdir():
        if not workspace_dir.is_dir(): continue
        for account_dir in workspace_dir.iterdir():
            if not account_dir.is_dir(): continue
            for session_dir in account_dir.iterdir():
                if not session_dir.is_dir(): continue
                if not session_dir.name.startswith("local_"): continue
                session_id = f"cowork:{session_dir.name}"
                if session_id in processed:
                    skip += 1
                    continue
                # Look for transcript files (try common locations/names)
                candidates = list(session_dir.glob("**/transcript.jsonl")) + \
                             list(session_dir.glob("**/messages.jsonl")) + \
                             list(session_dir.glob("**/*.transcript.jsonl"))
                if not candidates:
                    # Skip - we don't know the format yet
                    skip += 1
                    continue
                jsonl = candidates[0]
                messages = parse_jsonl(jsonl)
                if not messages or len(messages) < 2:
                    skip += 1
                    processed.add(session_id)
                    continue
                first_user, last_asst, tool_counts, model, ts = summarize(messages)
                if not first_user:
                    skip += 1
                    processed.add(session_id)
                    continue
                write_trace("cowork", session_dir.name.replace("local_", ""),
                            str(session_dir), first_user, last_asst,
                            tool_counts, model, ts, len(messages), "cowork-backfill")
                processed.add(session_id)
                new += 1
    return new, skip

def main():
    VAULT_TRACES.mkdir(parents=True, exist_ok=True)
    processed = load_state()
    initial = len(processed)
    print(f"State: {initial} sessions already processed")

    print("\n[Claude Code backfill]")
    cc_new, cc_skip = backfill_cc(processed)
    print(f"  +{cc_new} new traces, {cc_skip} skipped")

    print("\n[Cowork backfill]")
    co_new, co_skip = backfill_cowork(processed)
    print(f"  +{co_new} new traces, {co_skip} skipped")

    save_state(processed)
    print(f"\n[DONE] Total: +{cc_new + co_new} new, {len(processed) - initial} added to state")

if __name__ == "__main__":
    main()
