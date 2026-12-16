"""Drives the real server process over stdio, the way an MCP client does."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault-search.py")


def write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


def trace(project, title):
    return f'---\ntags: [agent-trace]\nproject: "[[01_Projects/{project}/index]]"\n---\n# Trace: {title}\nbody\n'


class McpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.vault = os.path.join(self.tmp, "vault")
        write(self.vault, "01_Projects/Mobile-App/CLAUDE.md", "# Mobile-App\nWe chose Zürich hosting for latency.\n")
        write(self.vault, "01_Projects/Mobile-App/long.md", "x" * 25000)
        write(self.vault, ".obsidian/secret.md", "hidden\n")
        write(self.tmp, "outside.md", "outside the vault\n")
        write(self.vault, "05_Agents/Traces/README.md", "# Traces\n")
        write(self.vault, "05_Agents/Traces/2026-01-01_aa_old.md", trace("Mobile-App", "old"))
        write(self.vault, "05_Agents/Traces/2026-01-03_bb_new.md", trace("Mobile-App", "new"))
        write(self.vault, "05_Agents/Traces/2026-01-02_cc_site.md", trace("Website", "site"))
        env = {**os.environ, "AGENT_VAULT_PATH": self.vault, "VAULT_SEARCH_DB": os.path.join(self.tmp, "i.db")}
        self.p = subprocess.Popen([sys.executable, SCRIPT, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, env=env)
        self.addCleanup(self.stop)
        self.n = 0

    def stop(self):
        self.p.communicate(timeout=20)  # closes stdin: the server must exit by itself
        self.assertEqual(self.p.returncode, 0)

    def send(self, raw):
        self.p.stdin.write(raw + b"\n")
        self.p.stdin.flush()

    def rpc(self, method, **params):
        self.n += 1
        self.send(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}).encode("utf-8"))
        reply = json.loads(self.p.stdout.readline())
        self.assertEqual(reply["id"], self.n)
        return reply

    def call(self, name, **arguments):
        r = self.rpc("tools/call", name=name, arguments=arguments)["result"]
        return r["content"][0]["text"], r["isError"]

    def test_handshake_and_tool_list(self):
        r = self.rpc("initialize", protocolVersion="2025-06-18", capabilities={},
                     clientInfo={"name": "t", "version": "0"})["result"]
        self.assertEqual(r["protocolVersion"], "2025-06-18")
        self.assertIn("tools", r["capabilities"])
        self.send(b'{"jsonrpc":"2.0","method":"notifications/initialized"}')  # must not be answered
        self.assertEqual(self.rpc("ping")["result"], {})
        names = [t["name"] for t in self.rpc("tools/list")["result"]["tools"]]
        self.assertEqual(names, ["search_vault", "read_note", "recent_traces"])

    def test_unknown_version_gets_ours(self):
        r = self.rpc("initialize", protocolVersion="1999-01-01", capabilities={})["result"]
        self.assertEqual(r["protocolVersion"], "2025-11-25")

    def test_search_sees_new_notes_without_a_manual_index(self):
        hits = json.loads(self.call("search_vault", query="zurich")[0])["hits"]
        self.assertEqual(hits[0]["path"], "01_Projects/Mobile-App/CLAUDE.md")
        self.assertIn("Zürich", hits[0]["snippet"])
        write(self.vault, "00_Inbox/fresh.md", "quokka\n")
        hits = json.loads(self.call("search_vault", query="quokka")[0])["hits"]
        self.assertEqual([h["path"] for h in hits], ["00_Inbox/fresh.md"])

    def test_search_project_filter_covers_traces(self):
        hits = json.loads(self.call("search_vault", query="trace", project="website")[0])["hits"]
        self.assertEqual([h["path"] for h in hits], ["05_Agents/Traces/2026-01-02_cc_site.md"])

    def test_read_note_and_continue(self):
        self.assertIn("Zürich", self.call("read_note", path="01_Projects/Mobile-App/CLAUDE.md")[0])
        first = self.call("read_note", path="01_Projects/Mobile-App/long.md")[0]
        self.assertIn("offset=20000", first)
        rest = self.call("read_note", path="01_Projects/Mobile-App/long.md", offset=20000)[0]
        self.assertEqual(rest, "x" * 5000)

    def test_read_note_stays_in_the_vault(self):
        for path in ("../outside.md", os.path.join(self.tmp, "outside.md"), ".obsidian/secret.md", "nope.md",
                     "01_Projects", "01_Projects/../../outside.md", "", None, 5):
            text, failed = self.call("read_note", path=path)
            self.assertTrue(failed, path)
            self.assertNotIn("outside the vault\n", text)

    def test_read_note_rejects_symlink_out_of_the_vault(self):
        try:
            os.symlink(os.path.join(self.tmp, "outside.md"), os.path.join(self.vault, "link.md"))
        except OSError:
            self.skipTest("symlinks need extra rights here")
        self.assertTrue(self.call("read_note", path="link.md")[1])

    def test_recent_traces(self):
        t = json.loads(self.call("recent_traces")[0])["traces"]
        self.assertEqual([x["date"] for x in t], ["2026-01-03", "2026-01-02", "2026-01-01"])
        t = json.loads(self.call("recent_traces", project="mobile-app", limit=1)[0])["traces"]
        self.assertEqual([x["title"] for x in t], ["Trace: new"])
        self.assertTrue(self.call("recent_traces", limit=0)[1])

    def test_bad_input_does_not_end_the_session(self):
        self.send(b"not json")
        self.assertEqual(json.loads(self.p.stdout.readline())["error"]["code"], -32700)
        self.send(b"[]")
        self.assertEqual(json.loads(self.p.stdout.readline())["error"]["code"], -32600)
        self.assertEqual(self.rpc("resources/list")["error"]["code"], -32601)
        self.assertEqual(self.rpc("tools/call", name="rm", arguments={})["error"]["code"], -32602)
        self.assertEqual(self.rpc("ping")["result"], {})


if __name__ == "__main__":
    unittest.main()
