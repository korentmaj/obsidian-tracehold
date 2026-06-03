#!/usr/bin/env python3
"""ChatGPT -> Vault importer. Resumable. Run multiple times until done.
Usage: python3 import.py [start_file_idx] [end_file_idx]   (default: all)

Configuration via environment variables:
  CHATGPT_EXPORT_DIR  Path to the unpacked ChatGPT export (contains conversations-*.json).
                      Default: ~/Downloads/chatgpt-export
  VAULT_PATH          Path to your vault root.
                      Default: ~/Documents/MyVault

Projects are auto-detected by scanning 01_Projects/*/ folder names in the vault.
A project matches a conversation when its (lowercased) folder name appears in the text.
"""
import json, os, re, glob, sys, datetime
from collections import Counter

EXPORT_DIR = os.environ.get(
    "CHATGPT_EXPORT_DIR", os.path.expanduser("~/Downloads/chatgpt-export"))
VAULT_DIR = os.environ.get(
    "VAULT_PATH", os.path.expanduser("~/Documents/MyVault"))
KNOWLEDGE_DIR = os.path.join(VAULT_DIR, "08_Knowledge", "chatgpt")
ARCHIVE_DIR   = os.path.join(VAULT_DIR, "04_Archive", "chatgpt")
STATE_FILE    = os.path.join(KNOWLEDGE_DIR, "_processed_ids.txt")
TIER_A_PERCENT = 10


def discover_projects(vault_dir):
    """Auto-detect projects by scanning 01_Projects/*/ folder names.

    Returns a dict mapping each project folder name to a list of lowercase
    keyword(s) used to match it in conversation text. By default the only
    keyword is the project's own folder name (lowercased)."""
    projects = {}
    projects_root = os.path.join(vault_dir, "01_Projects")
    if not os.path.isdir(projects_root):
        return projects
    for name in sorted(os.listdir(projects_root)):
        if name.startswith(".") or name.startswith("_"):
            continue
        if not os.path.isdir(os.path.join(projects_root, name)):
            continue
        projects[name] = [name.lower()]
    return projects


PROJECTS = discover_projects(VAULT_DIR)

DECISION_KW = [
    "what should", "should i", "is it better", "would it be",
    "what if", "does not work", "doesn't work", "works", "lesson",
    "next time", "i realized", "decision", "let me think",
    "the problem is", "challenge"
]
NOISE_KW = ["translate", "fix spelling", "spelling"]

def slugify(s):
    s = s.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"\s+", "-", s)
    return re.sub(r"-+", "-", s).strip("-")[:50] or "untitled"

def linearize(conv):
    mapping = conv.get("mapping", {})
    if not mapping: return []
    current = conv.get("current_node")
    if not current:
        nodes = [n.get("message") for n in mapping.values() if n.get("message")]
        return sorted([m for m in nodes if m], key=lambda m: m.get("create_time") or 0)
    chain = []; seen = set()
    while current and current in mapping and current not in seen:
        seen.add(current)
        node = mapping[current]
        msg = node.get("message")
        if msg: chain.append(msg)
        current = node.get("parent")
    return list(reversed(chain))

def msg_text(msg):
    if not msg: return ""
    parts = (msg.get("content") or {}).get("parts", [])
    out = []
    for p in parts:
        if isinstance(p, str): out.append(p)
        elif isinstance(p, dict):
            t = p.get("text") or p.get("transcription") or ""
            if t: out.append(t)
    return "\n".join(out).strip()

def role_of(msg):
    return (msg.get("author") or {}).get("role") or "unknown"

def score_conv(messages, full_lower, char_count):
    score = min(50, char_count // 200)
    for kw in DECISION_KW:
        if kw in full_lower: score += 5
    score += min(15, full_lower.count("```"))
    for kw in NOISE_KW:
        if kw in full_lower: score -= 15
    if char_count < 500: score -= 20
    if len(messages) >= 10: score += 10
    if len(messages) >= 30: score += 10
    return max(0, score)

def detect_projects(text_lower):
    matched = []
    for project, kws in PROJECTS.items():
        for kw in kws:
            if kw in text_lower:
                matched.append(project); break
    return matched

def write_full_md(conv, project, target_dir):
    slug = slugify(conv["title"])
    target = os.path.join(target_dir, f"{conv['date']}_{slug}.md")
    n = 2
    while os.path.exists(target):
        target = os.path.join(target_dir, f"{conv['date']}_{slug}-{n}.md")
        n += 1
    tags = ["chatgpt", "tier-a"] + [p.lower() for p in conv["projects"]]
    fm = ["---",
          f"tags: [{', '.join(tags)}]",
          "source: chatgpt",
          f"date: {conv['date']}",
          f"chat-id: {conv['id']}",
          f"score: {conv['score']}",
          f"msg-count: {conv['msg_count']}",
          f"char-count: {conv['char_count']}",
          f"model: {conv['model']}",
          f"has-code: {str(conv['has_code']).lower()}",
          f"primary-project: {project or 'general'}",
          "---", ""]
    body = [f"# {conv['title']}", "",
            f"**Date:** {conv['date']} | **Messages:** {conv['msg_count']} | **Score:** {conv['score']}"]
    if conv["projects"]:
        body.append("**Projects:** " + ", ".join(f"[[01_Projects/{p}/index|{p}]]" for p in conv["projects"]))
    body += ["", "---", ""]
    for m in conv["messages"]:
        role = role_of(m); text = msg_text(m)
        if not text or role == "system": continue
        if role == "user": body.append("### USER")
        elif role == "assistant": body.append("### CHATGPT")
        elif role == "tool": body.append("### TOOL")
        else: body.append(f"### {role}")
        body += ["", text, ""]
    with open(target, "w", encoding="utf-8") as fp:
        fp.write("\n".join(fm + body))

def write_stub_md(conv, project, target_dir):
    slug = slugify(conv["title"])
    target = os.path.join(target_dir, f"{conv['date']}_{slug}.md")
    n = 2
    while os.path.exists(target):
        target = os.path.join(target_dir, f"{conv['date']}_{slug}-{n}.md")
        n += 1
    tags = ["chatgpt", "archive", "stub"] + [p.lower() for p in conv["projects"]]
    fm = ["---",
          f"tags: [{', '.join(tags)}]",
          "source: chatgpt",
          f"date: {conv['date']}",
          f"chat-id: {conv['id']}",
          f"score: {conv['score']}",
          f"msg-count: {conv['msg_count']}",
          f"char-count: {conv['char_count']}",
          f"primary-project: {project or 'general'}",
          "---", ""]
    body = [f"# {conv['title']}", "",
            f"**Date:** {conv['date']} | **Messages:** {conv['msg_count']} | **Score:** {conv['score']}",
            "", "## First user question", "",
            conv["first_user"][:500] or "_(none)_",
            "", "## Last response", "",
            conv["last_asst"][:500] or "_(none)_", ""]
    with open(target, "w", encoding="utf-8") as fp:
        fp.write("\n".join(fm + body))

def load_processed():
    if not os.path.exists(STATE_FILE): return set()
    with open(STATE_FILE) as fp: return set(line.strip() for line in fp if line.strip())

def save_processed(ids):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "a") as fp:
        for cid in ids: fp.write(cid + "\n")

def main():
    os.makedirs(KNOWLEDGE_DIR, exist_ok=True)
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    for project in list(PROJECTS.keys()) + ["general"]:
        os.makedirs(os.path.join(KNOWLEDGE_DIR, project), exist_ok=True)

    files = sorted(glob.glob(os.path.join(EXPORT_DIR, "conversations-*.json")))
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    end   = int(sys.argv[2]) if len(sys.argv) > 2 else len(files)
    files = files[start:end]

    processed = load_processed()
    # Adaptive cutoff: if we don't have a cutoff yet, estimate from scores
    # For resumability, use fixed cutoff of 50 (tuned later)
    cutoff = 75
    if os.path.exists(os.path.join(KNOWLEDGE_DIR, "_cutoff.txt")):
        cutoff = int(open(os.path.join(KNOWLEDGE_DIR, "_cutoff.txt")).read().strip())

    new_ids = []
    stats = Counter()
    print(f"Processing files {start}..{start+len(files)-1}, cutoff={cutoff}", file=sys.stderr)
    for fi, f in enumerate(files):
        with open(f, "r", encoding="utf-8") as fp: data = json.load(fp)
        for conv in data:
            cid = conv.get("conversation_id") or conv.get("id")
            if cid in processed: continue
            messages = linearize(conv)
            if not messages: continue
            user_msgs = [m for m in messages if role_of(m) == "user"]
            asst_msgs = [m for m in messages if role_of(m) == "assistant"]
            first_user = msg_text(user_msgs[0]) if user_msgs else ""
            last_asst  = msg_text(asst_msgs[-1]) if asst_msgs else ""
            full_text = "\n".join(msg_text(m) for m in messages)
            char_count = len(full_text)
            score = score_conv(messages, full_text.lower(), char_count)
            projects = detect_projects(full_text.lower())
            ct = conv.get("create_time") or 0
            try:
                dt = datetime.datetime.fromtimestamp(ct)
                date_str = dt.strftime("%Y-%m-%d"); year = dt.strftime("%Y")
            except:
                date_str = "unknown"; year = "unknown"
            title = (conv.get("title") or "").strip() or first_user[:80] or "Untitled"
            c = {"id": cid, "title": title, "date": date_str, "msg_count": len(messages),
                 "char_count": char_count, "score": score, "projects": projects,
                 "has_code": "```" in full_text, "first_user": first_user[:500],
                 "last_asst": last_asst[:500], "model": conv.get("default_model_slug") or "",
                 "messages": messages}
            primary = projects[0] if projects else None
            if score >= cutoff:
                td = os.path.join(KNOWLEDGE_DIR, primary or "general")
                write_full_md(c, primary, td)
                stats["tier_a"] += 1
                stats[f"tier_a_{primary or 'general'}"] += 1
            else:
                td = os.path.join(ARCHIVE_DIR, year)
                os.makedirs(td, exist_ok=True)
                write_stub_md(c, primary, td)
                stats["stub"] += 1
                stats[f"year_{year}"] += 1
            new_ids.append(cid)
        if (fi+1) % 5 == 0 or fi == len(files)-1:
            save_processed(new_ids); new_ids = []
            print(f"  [{fi+1}/{len(files)}] tier_a={stats['tier_a']} stub={stats['stub']}", file=sys.stderr)
    save_processed(new_ids)
    print("\nDONE THIS RUN", file=sys.stderr)
    for k,v in sorted(stats.items()):
        print(f"  {k}: {v}", file=sys.stderr)

if __name__ == "__main__":
    main()
