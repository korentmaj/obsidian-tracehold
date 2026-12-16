#!/usr/bin/env node
// codex-trace.js
// OpenAI Codex CLI "notify" hook -> writes a trace .md to <vault>/05_Agents/Traces/
//
// Codex invokes a notify program with one JSON argument on certain events
// (notably "agent-turn-complete"). We use that signal, then enrich the trace
// by reading the most recent Codex session rollout file under ~/.codex/sessions/.
//
// Wire it up in ~/.codex/config.toml:
//   notify = ["node", "<home>/.agent-vault/codex-trace.js"]
//
// Vault location is resolved at runtime (NOT hardcoded), in this order:
//   1. env AGENT_VAULT_PATH
//   2. ~/.agent-vault/config.json  ->  { "vaultPath": "..." }
//   3. ~/Documents/MyVault   (fallback default)
//
// Cost: $0. Never blocks Codex: any error -> process.exit(0).

const fs = require("fs");
const path = require("path");
const os = require("os");

function logErr(msg) { process.stderr.write("[codex-trace] " + msg + "\n"); }

function resolveVaultPath() {
  if (process.env.AGENT_VAULT_PATH) return process.env.AGENT_VAULT_PATH;
  try {
    const cfg = path.join(os.homedir(), ".agent-vault", "config.json");
    if (fs.existsSync(cfg)) {
      const v = JSON.parse(fs.readFileSync(cfg, "utf8").replace(/^\uFEFF/, "")).vaultPath;
      if (v) return v;
    }
  } catch (e) { logErr("config read: " + e.message); }
  return path.join(os.homedir(), "Documents", "MyVault");
}

const VAULT_TRACES_DIR = path.join(resolveVaultPath(), "05_Agents", "Traces");
const CODEX_SESSIONS_DIR = path.join(os.homedir(), ".codex", "sessions");

function slugify(s) {
  return (s || "untitled").toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, "-")
    .replace(/^-|-$/g, "").slice(0, 60) || "untitled";
}

function timestamp() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return {
    date: d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate()),
    iso: d.toISOString(),
  };
}

function clip(s, n) {
  if (!s) return "";
  s = String(s).trim();
  return s.length > n ? s.slice(0, n) + "..." : s;
}

// Recursively find the most recently modified rollout-*.jsonl under ~/.codex/sessions/
function findLatestRollout(dir) {
  let best = null;
  function walk(d) {
    let entries;
    try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch { return; }
    for (const e of entries) {
      const full = path.join(d, e.name);
      if (e.isDirectory()) walk(full);
      else if (e.isFile() && e.name.startsWith("rollout-") && e.name.endsWith(".jsonl")) {
        try {
          const mt = fs.statSync(full).mtimeMs;
          if (!best || mt > best.mt) best = { path: full, mt };
        } catch {}
      }
    }
  }
  walk(dir);
  return best ? best.path : null;
}

function textFromContent(content) {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return "";
  return content.map((b) => {
    if (!b) return "";
    if (typeof b === "string") return b;
    return b.text || b.input_text || b.output_text || "";
  }).filter(Boolean).join("\n");
}

function parseRollout(rolloutPath) {
  const out = {
    sessionId: "", cwd: "", model: "",
    firstUser: "", lastAssistant: "", toolCounts: {}, lineCount: 0,
  };
  if (!rolloutPath || !fs.existsSync(rolloutPath)) return out;
  const lines = fs.readFileSync(rolloutPath, "utf8").split("\n").filter(Boolean);
  out.lineCount = lines.length;
  for (const line of lines) {
    let obj; try { obj = JSON.parse(line); } catch { continue; }
    const p = obj.payload || obj;
    // session metadata line
    if (obj.type === "session_meta" || p.id || p.cwd) {
      if (p.id && !out.sessionId) out.sessionId = String(p.id);
      if (p.cwd && !out.cwd) out.cwd = String(p.cwd);
      if (p.model && !out.model) out.model = String(p.model);
    }
    // message items (user / assistant)
    const itemType = p.type || obj.type;
    if (itemType === "message" || p.role) {
      const role = p.role;
      const txt = textFromContent(p.content);
      if (role === "user" && txt && !out.firstUser) out.firstUser = txt;
      if (role === "assistant" && txt) out.lastAssistant = txt;
    }
    // tool / shell calls
    if (itemType === "function_call" || itemType === "local_shell_call" ||
        itemType === "custom_tool_call" || itemType === "tool_call") {
      const name = p.name || p.tool_name || itemType;
      out.toolCounts[name] = (out.toolCounts[name] || 0) + 1;
    }
  }
  return out;
}

function main() {
  // notify payload arrives as argv[2] (argv[0]=node, argv[1]=this script)
  let notify = {};
  const raw = process.argv[2];
  if (raw) { try { notify = JSON.parse(raw); } catch (e) { logErr("argv parse: " + e.message); } }

  const rolloutPath = findLatestRollout(CODEX_SESSIONS_DIR);
  const r = parseRollout(rolloutPath);

  // Prefer notify payload where present, fall back to rollout.
  const inputMsgs = Array.isArray(notify["input-messages"]) ? notify["input-messages"].join("\n") : "";
  const firstUser = r.firstUser || inputMsgs || "";
  const lastAssistant = notify["last-assistant-message"] || r.lastAssistant || "";
  const sessionId = r.sessionId || notify["turn-id"] || "unknown";
  const cwd = r.cwd || process.cwd();

  if (!firstUser && !lastAssistant) { logErr("no content found; skipping"); process.exit(0); }

  const { date, iso } = timestamp();
  const slug = slugify((firstUser || "codex-session").split("\n")[0]);
  const sidShort = String(sessionId).replace(/[^a-zA-Z0-9]/g, "").slice(0, 8) || "nosess";

  if (!fs.existsSync(VAULT_TRACES_DIR)) fs.mkdirSync(VAULT_TRACES_DIR, { recursive: true });

  let filename = date + "_" + sidShort + "_" + slug + ".md";
  const existing = fs.readdirSync(VAULT_TRACES_DIR)
    .find((f) => f.includes("_" + sidShort + "_") && f.endsWith(".md"));
  if (existing) filename = existing;
  const filepath = path.join(VAULT_TRACES_DIR, filename);

  // project detection from cwd
  let projectLink = null;
  const segs = cwd.replace(/\\/g, "/").split("/");
  const i = segs.findIndex((s) => s === "01_Projects");
  if (i >= 0 && segs[i + 1]) projectLink = "01_Projects/" + segs[i + 1] + "/index";

  const toolSummary = Object.entries(r.toolCounts)
    .sort((a, b) => b[1] - a[1])
    .map(([n, c]) => "- " + n + ": " + c).join("\n");

  const fm = [
    "---",
    "tags: [agent-trace, codex]",
    "date: " + date,
    "last-update: " + iso,
    "agent: codex",
    "model: " + (r.model || "unknown"),
    "session: " + sessionId,
    "cwd: " + cwd.replace(/\\/g, "/"),
    "message-count: " + r.lineCount,
    projectLink ? 'project: "[[' + projectLink + ']]"' : "project: ",
    "status: completed",
    "---", ""
  ].join("\n");

  const title = clip((firstUser || "Codex session").split("\n")[0], 100);
  const body = [
    "# Trace: " + title, "",
    "**Last update:** " + iso,
    "**CWD:** `" + cwd + "`",
    projectLink ? "**Project:** [[" + projectLink + "]]" : "",
    "",
    "## Prompt", "", "```", clip(firstUser, 4000), "```", "",
    "## Final response (summary)", "", clip(lastAssistant, 4000), "",
    "## Tool calls", "", toolSummary || "_(no tool calls captured)_", "",
    "## Stats", "",
    "- Rollout lines: " + r.lineCount,
    "- Unique tools used: " + Object.keys(r.toolCounts).length,
    "- Total tool calls: " + Object.values(r.toolCounts).reduce((a, b) => a + b, 0),
    "",
    "---",
    "_Generated automatically by the Codex notify hook (codex-trace.js)._",
    ""
  ].filter((l) => l !== null).join("\n");

  fs.writeFileSync(filepath, fm + body, "utf8");
  logErr("wrote " + filepath);
  process.exit(0);
}

try { main(); } catch (e) { logErr("fatal: " + e.message); process.exit(0); }
