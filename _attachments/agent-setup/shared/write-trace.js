#!/usr/bin/env node
// write-trace.js
// Claude Code Stop / SessionEnd hook -> writes a trace .md to <vault>/05_Agents/Traces/
//
// Cost: $0 (reads the local transcript, no API calls). Runtime: ~100ms.
//
// Vault location is resolved at runtime (NOT hardcoded), in this order:
//   1. env AGENT_VAULT_PATH
//   2. ~/.agent-vault/config.json  ->  { "vaultPath": "..." }
//   3. ~/Documents/MyVault   (fallback default)
//
// Stable filename per session (session_id-based) so repeated Stop-hook
// invocations for the same session OVERWRITE the same file instead of piling up.
// The hook is designed to NEVER block the agent: any error -> process.exit(0).

const fs = require("fs");
const path = require("path");
const os = require("os");

function logErr(msg) { process.stderr.write("[write-trace] " + msg + "\n"); }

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

function readStdin() {
  return new Promise((resolve) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (c) => (data += c));
    process.stdin.on("end", () => resolve(data));
  });
}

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
    time: p(d.getHours()) + p(d.getMinutes()),
    iso: d.toISOString(),
  };
}

function readTranscript(tp) {
  if (!tp || !fs.existsSync(tp)) return [];
  return fs.readFileSync(tp, "utf8").split("\n").filter(Boolean)
    .map((l) => { try { return JSON.parse(l); } catch { return null; } })
    .filter(Boolean);
}

function extractText(content) {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return "";
  return content.filter((b) => b && b.type === "text" && b.text)
    .map((b) => b.text).join("\n");
}

function summarize(messages) {
  let firstUserPrompt = "", lastAssistantText = "", model = "";
  const toolCounts = {};
  for (const m of messages) {
    const role = m.role || (m.message && m.message.role);
    const content = m.content || (m.message && m.message.content);
    if (!role || !content) continue;
    if (m.message && m.message.model) model = m.message.model;
    if (m.model) model = m.model;
    if (role === "user" && !firstUserPrompt) firstUserPrompt = extractText(content);
    if (role === "assistant") {
      const t = extractText(content);
      if (t) lastAssistantText = t;
      if (Array.isArray(content)) {
        for (const b of content) {
          if (b && b.type === "tool_use" && b.name) {
            toolCounts[b.name] = (toolCounts[b.name] || 0) + 1;
          }
        }
      }
    }
  }
  return { firstUserPrompt, lastAssistantText, toolCounts, model };
}

function clip(s, n) {
  if (!s) return "";
  s = s.trim();
  return s.length > n ? s.slice(0, n) + "..." : s;
}

function detectProject(cwd) {
  if (!cwd) return null;
  const segs = cwd.replace(/\\/g, "/").split("/");
  const i = segs.findIndex((s) => s === "01_Projects");
  if (i >= 0 && segs[i + 1]) return "01_Projects/" + segs[i + 1] + "/index";
  return null;
}

async function main() {
  let hi = {};
  try { const r = await readStdin(); if (r && r.trim()) hi = JSON.parse(r); }
  catch (e) { logErr("stdin parse: " + e.message); }

  const transcriptPath = hi.transcript_path || process.env.CLAUDE_TRANSCRIPT_PATH || "";
  const sessionId = hi.session_id || "unknown";
  const cwd = hi.cwd || process.cwd();
  const eventName = hi.hook_event_name || "Unknown";

  const messages = readTranscript(transcriptPath);
  if (!messages.length) { logErr("no transcript: " + transcriptPath); process.exit(0); }

  const { firstUserPrompt, lastAssistantText, toolCounts, model } = summarize(messages);
  const { date, iso } = timestamp();
  const slug = slugify(firstUserPrompt.split("\n")[0]);
  const projectLink = detectProject(cwd);

  if (!fs.existsSync(VAULT_TRACES_DIR)) fs.mkdirSync(VAULT_TRACES_DIR, { recursive: true });

  const sidShort = (sessionId || "unknown").replace(/[^a-zA-Z0-9]/g, "").slice(0, 8) || "nosess";
  let filename = date + "_" + sidShort + "_" + slug + ".md";
  if (fs.existsSync(VAULT_TRACES_DIR)) {
    const existing = fs.readdirSync(VAULT_TRACES_DIR)
      .find((f) => f.includes("_" + sidShort + "_") && f.endsWith(".md"));
    if (existing) filename = existing;
  }
  const filepath = path.join(VAULT_TRACES_DIR, filename);

  const toolSummary = Object.entries(toolCounts)
    .sort((a, b) => b[1] - a[1])
    .map(([n, c]) => "- " + n + ": " + c).join("\n");

  const status = eventName === "SessionEnd" ? "completed" : "in-progress";

  const fm = [
    "---",
    "tags: [agent-trace, claude-code]",
    "date: " + date,
    "last-update: " + iso,
    "agent: claude-code",
    "model: " + (model || "unknown"),
    "session: " + sessionId,
    "cwd: " + cwd.replace(/\\/g, "/"),
    "last-event: " + eventName,
    "message-count: " + messages.length,
    projectLink ? 'project: "[[' + projectLink + ']]"' : "project: ",
    "status: " + status,
    "---", ""
  ].join("\n");

  const title = clip(firstUserPrompt.split("\n")[0] || "Untitled", 100);
  const body = [
    "# Trace: " + title, "",
    "**Last update:** " + iso,
    "**CWD:** `" + cwd + "`",
    projectLink ? "**Project:** [[" + projectLink + "]]" : "",
    "",
    "## Prompt", "", "```", clip(firstUserPrompt, 4000), "```", "",
    "## Final response (summary)", "", clip(lastAssistantText, 4000), "",
    "## Tool calls", "", toolSummary || "_(no tool calls)_", "",
    "## Stats", "",
    "- Message count: " + messages.length,
    "- Unique tools used: " + Object.keys(toolCounts).length,
    "- Total tool calls: " + Object.values(toolCounts).reduce((a, b) => a + b, 0),
    "",
    "---",
    "_Generated automatically by the Claude Code hook (write-trace.js)._",
    ""
  ].filter((l) => l !== null).join("\n");

  fs.writeFileSync(filepath, fm + body, "utf8");
  logErr("wrote " + filepath);
  process.exit(0);
}

main().catch((e) => { logErr("fatal: " + e.message); process.exit(0); });
