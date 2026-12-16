import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.test_mcp import SCRIPT, write


class CliTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.vault = os.path.join(self.home, "my vault")
        write(self.vault, "01_Projects/Website/CLAUDE.md", "# Website\nChecklist for the Reykjavík launch ✓\n")
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith("VAULT_SEARCH_") and k != "AGENT_VAULT_PATH"}
        self.env.update(HOME=self.home, USERPROFILE=self.home)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, encoding="utf-8", env=self.env)

    def config(self, encoding):
        os.makedirs(os.path.join(self.home, ".agent-vault"), exist_ok=True)
        with open(os.path.join(self.home, ".agent-vault", "config.json"), "w", encoding=encoding) as f:
            json.dump({"vaultPath": self.vault}, f)

    def test_vault_from_config_file_with_and_without_bom(self):  # Windows PowerShell 5.1 writes a BOM
        for encoding in ("utf-8", "utf-8-sig"):
            self.config(encoding)
            r = self.run_cli("reykjavik launch", "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)[0]["path"], "01_Projects/Website/CLAUDE.md")

    def test_vault_argument_and_plain_output(self):
        r = self.run_cli("launch", "--vault", self.vault)
        self.assertIn("01_Projects/Website/CLAUDE.md  # Website", r.stdout)
        self.assertIn("✓", r.stdout)

    def test_index_stays_out_of_the_vault(self):
        r = self.run_cli("index", "--vault", self.vault)
        stats = json.loads(r.stdout)
        self.assertEqual((stats["files"], stats["changed"]), (1, 1))
        self.assertTrue(stats["db"].startswith(os.path.join(self.home, ".agent-vault")))
        self.assertEqual(json.loads(self.run_cli("index", "--vault", self.vault).stdout)["changed"], 0)
        self.assertEqual(json.loads(self.run_cli("index", "--full", "--vault", self.vault).stdout)["changed"], 1)

    def test_clear_errors(self):
        self.assertIn("vault not found", self.run_cli("x").stderr)
        self.assertIn("empty query", self.run_cli(" ", "--vault", self.vault).stderr)
        self.assertIn("no hits in project", self.run_cli("x", "--project", "Nope", "--vault", self.vault).stderr)


if __name__ == "__main__":
    unittest.main()
