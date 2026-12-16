import os
import shutil
import tempfile
import sqlite3
import time
import unittest
from unittest import mock

try:
    import numpy as np
except ImportError:  # the zero-dependency install: BM25 only
    np = None

from vault_search import core

needs_numpy = unittest.skipUnless(np, "vectors need numpy")


class FakeEmbedder:
    """Deterministic bag-of-letters vectors; records every text it was asked to encode."""

    def __init__(self):
        self.seen = []

    def encode(self, texts, is_query=False):
        if not is_query:
            self.seen.extend(texts)
        out = np.zeros((len(texts), 26), dtype=np.float32)
        for i, t in enumerate(texts):
            for ch in t.lower():
                if "a" <= ch <= "z":
                    out[i, ord(ch) - 97] += 1
        out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
        return out


def fake():
    return FakeEmbedder() if np else None  # without numpy the same tests run on BM25 alone


class BrokenEmbedder:
    def encode(self, texts, is_query=False):
        raise RuntimeError("CUDA out of memory")


def write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


class ChunkerTest(unittest.TestCase):
    def test_splits_on_headings_and_keeps_heading(self):
        text = "intro line\n# Alpha\nalpha body\n## Beta\nbeta body\n"
        chunks = core.chunk(text)
        self.assertEqual([h for h, _ in chunks], ["", "Alpha", "Beta"])
        self.assertIn("alpha body", chunks[1][1])
        self.assertNotIn("beta body", chunks[1][1])

    def test_long_section_is_split_under_limit(self):
        text = "# Big\n" + "\n".join("word " * 50 for _ in range(40))
        chunks = core.chunk(text, max_chars=1000)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(t) <= 1100 for _, t in chunks))
        self.assertTrue(all(h == "Big" for h, _ in chunks))

    def test_heading_inside_code_fence_is_not_a_split(self):
        text = "# Real\n```\n# comment\n```\nafter\n"
        self.assertEqual(len(core.chunk(text)), 1)

    def test_empty_text_gives_no_chunks(self):
        self.assertEqual(core.chunk("   \n\n"), [])


class ProjectTest(unittest.TestCase):
    def test_project_from_path(self):
        self.assertEqual(core.project_of("01_Projects/Chamber/CLAUDE.md"), "Chamber")
        self.assertEqual(core.project_of("05_Agents/Traces/by-project/Language-App/x.md"), "Language-App")
        self.assertEqual(core.project_of("03_Resources/People/Sam.md"), "")

    def test_project_from_trace_frontmatter(self):
        trace = '---\nagent: codex\nproject: "[[01_Projects/Mobile-App/index]]"\n---\n# Trace\n'
        self.assertEqual(core.project_of("05_Agents/Traces/2026-01-02_a_b.md", trace), "Mobile-App")
        body_only = '---\nproject: \n---\nproject: "[[01_Projects/Other/index]]"\n'
        self.assertEqual(core.project_of("05_Agents/Traces/2026-01-02_a_b.md", body_only), "")


class IndexTest(unittest.TestCase):
    def setUp(self):
        self.vault = tempfile.mkdtemp()
        self.db = os.path.join(tempfile.mkdtemp(), "index.db")
        write(self.vault, "01_Projects/Mobile-App/CLAUDE.md", "# Mobile-App\nfaçade protection against pigeon, WordPress\n")
        write(self.vault, "01_Projects/Chamber/CLAUDE.md", "# Chamber\nhyperbaric chamber Malmö\n")
        write(self.vault, "03_Resources/People/Sam.md", "# Sam\ncolleague\n")
        write(self.vault, ".claude/worktrees/x/01_Projects/Mobile-App/CLAUDE.md", "# copy\npigeon duplicate\n")
        write(self.vault, ".obsidian/workspace.md", "pigeon\n")
        write(self.vault, "node_modules/pkg/README.md", "pigeon backup\n")

    def tearDown(self):
        shutil.rmtree(self.vault, ignore_errors=True)

    def paths(self, con):
        return sorted(r[0] for r in con.execute("select distinct path from chunks"))

    def test_excludes_dot_folders(self):
        con = core.connect(self.db)
        core.index(con, self.vault, fake())
        self.assertEqual(self.paths(con), [
            "01_Projects/Chamber/CLAUDE.md", "01_Projects/Mobile-App/CLAUDE.md", "03_Resources/People/Sam.md"])

    @needs_numpy
    def test_incremental_only_touches_changed_and_removed(self):
        con = core.connect(self.db)
        emb = fake()
        core.index(con, self.vault, emb)
        self.assertEqual(len(emb.seen), 3)

        emb2 = fake()
        stats = core.index(con, self.vault, emb2)
        self.assertEqual(emb2.seen, [])
        self.assertEqual(stats["changed"], 0)

        time.sleep(0.01)
        write(self.vault, "01_Projects/Mobile-App/CLAUDE.md", "# Mobile-App\nnew text about netting\n")
        os.remove(os.path.join(self.vault, "03_Resources/People/Sam.md"))
        write(self.vault, "01_Projects/New/CLAUDE.md", "# New\nfresh\n")
        emb3 = fake()
        stats = core.index(con, self.vault, emb3)
        self.assertEqual(len(emb3.seen), 2)
        self.assertTrue(any("netting" in t for t in emb3.seen))
        self.assertEqual((stats["changed"], stats["removed"]), (2, 1))
        self.assertNotIn("03_Resources/People/Sam.md", self.paths(con))
        # FTS stays in sync: the old text is gone, the new text is findable
        self.assertEqual(core.bm25(con, "WordPress"), [])
        self.assertEqual(con.execute("select path from chunks where id=?",
                                     (core.bm25(con, "netting")[0],)).fetchone()[0],
                         "01_Projects/Mobile-App/CLAUDE.md")

    @needs_numpy
    def test_index_without_embedder_then_backfills_vectors(self):
        con = core.connect(self.db)
        core.index(con, self.vault, None)
        self.assertEqual(con.execute("select count(*) from chunks where vec is null").fetchone()[0], 3)
        emb = fake()
        core.index(con, self.vault, emb)
        self.assertEqual(len(emb.seen), 3)
        self.assertEqual(con.execute("select count(*) from chunks where vec is null").fetchone()[0], 0)

    def test_locked_known_file_keeps_its_chunks(self):
        con = core.connect(self.db)
        core.index(con, self.vault)
        time.sleep(0.01)
        write(self.vault, "01_Projects/Mobile-App/CLAUDE.md", "# Mobile-App\nchanged while locked\n")
        real_open = open

        def locked(path, *a, **kw):
            if str(path).replace(os.sep, "/").endswith("Mobile-App/CLAUDE.md"):
                raise PermissionError(13, "locked by sync")
            return real_open(path, *a, **kw)
        with mock.patch("builtins.open", locked):
            stats = core.index(con, self.vault)
        self.assertEqual(stats["removed"], 0)
        self.assertIn("01_Projects/Mobile-App/CLAUDE.md", self.paths(con))

    def test_vanished_file_is_dropped(self):
        con = core.connect(self.db)
        core.index(con, self.vault)
        real_stat = os.stat

        def gone(path, *a, **kw):
            if str(path).replace(os.sep, "/").endswith("Sam.md"):
                raise FileNotFoundError(2, "vanished")
            return real_stat(path, *a, **kw)
        with mock.patch("os.stat", gone):
            stats = core.index(con, self.vault)
        self.assertEqual(stats["removed"], 1)
        self.assertNotIn("03_Resources/People/Sam.md", self.paths(con))

    def test_missing_vault_keeps_the_index(self):
        con = core.connect(self.db)
        core.index(con, self.vault)
        with self.assertRaises(FileNotFoundError):
            core.index(con, self.vault + "-unmounted")
        self.assertEqual(len(self.paths(con)), 3)

    def test_readonly_connection_cannot_write(self):
        core.index(core.connect(self.db), self.vault)
        ro = core.connect(self.db, readonly=True)
        self.assertEqual(ro.execute("select count(distinct path) from chunks").fetchone()[0], 3)
        with self.assertRaises(sqlite3.OperationalError):
            ro.execute("delete from chunks")

    def test_full_rebuild_is_one_transaction_for_wal_readers(self):
        writer = core.connect(self.db)
        core.index(writer, self.vault)
        reader = core.connect(self.db)
        core.reset(writer)
        # mid-rebuild: the reader still sees the old index, not an empty one
        self.assertEqual(reader.execute("select count(*) from chunks").fetchone()[0], 3)
        self.assertTrue(core.search(reader, "pigeon", mode="bm25"))
        stats = core.index(writer, self.vault)
        self.assertEqual(stats["changed"], 3)
        self.assertEqual(reader.execute("select count(*) from chunks").fetchone()[0], 3)
        self.assertEqual(core.bm25(reader, "Malmö") != [], True)

    @needs_numpy
    def test_imported_archive_embeds_only_first_chunks(self):
        write(self.vault, "08_Knowledge/chatgpt/X/long.md", "".join(f"# S{i}\nbody {i}\n" for i in range(6)))
        con = core.connect(self.db)
        emb = fake()
        core.index(con, self.vault, emb)
        self.assertEqual(len(emb.seen), 3 + core.ARCHIVE_CAP)
        self.assertEqual(con.execute("select count(*) from fts where fts match 'body'").fetchone()[0], 6)  # all in BM25


class FusionTest(unittest.TestCase):
    def test_rrf(self):
        fused = core.rrf([[1, 2, 3], [3, 1, 4]], k=60)
        self.assertEqual(fused[:2], [1, 3])
        self.assertEqual(set(fused), {1, 2, 3, 4})
        self.assertAlmostEqual(core.rrf_scores([[1, 2], [2]], k=60)[2], 1 / 62 + 1 / 61)


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.vault = tempfile.mkdtemp()
        self.db = os.path.join(tempfile.mkdtemp(), "index.db")
        write(self.vault, "01_Projects/Mobile-App/CLAUDE.md", "# Mobile-App\nfaçade protection against pigeon, WordPress site\n")
        write(self.vault, "01_Projects/Chamber/CLAUDE.md", "# Chamber\nhyperbaric chamber Malmö\n")
        write(self.vault, "03_Resources/People/Sam.md", "# Sam\ncolleague, knows WordPress\n")
        self.con = core.connect(self.db)
        core.index(self.con, self.vault, fake())

    def test_bm25_is_diacritic_insensitive(self):
        hits = core.search(self.con, "facade pigeon", mode="bm25")
        self.assertEqual(hits[0]["path"], "01_Projects/Mobile-App/CLAUDE.md")

    def test_hybrid_falls_back_to_bm25_without_embedder(self):
        for emb in (None, BrokenEmbedder()):
            hits = core.search(self.con, "hyperbaric chamber", mode="hybrid", embedder=emb)
            self.assertEqual(hits[0]["path"], "01_Projects/Chamber/CLAUDE.md")
            self.assertEqual(hits[0]["mode"], "bm25")

    @needs_numpy
    def test_hybrid_uses_vectors(self):
        hits = core.search(self.con, "hyperbaric chamber", mode="hybrid", embedder=fake())
        self.assertEqual(hits[0]["path"], "01_Projects/Chamber/CLAUDE.md")
        self.assertEqual(hits[0]["mode"], "hybrid")

    def test_project_filter_and_unique_paths(self):
        hits = core.search(self.con, "WordPress", mode="bm25", project="Mobile-App")
        self.assertEqual([h["path"] for h in hits], ["01_Projects/Mobile-App/CLAUDE.md"])

    @needs_numpy
    def test_rerank_reorders(self):
        class Rev:
            def score(self, q, texts):
                return [1.0 if "Sam" in t or "colleague" in t else 0.0 for t in texts]
        hits = core.search(self.con, "WordPress", mode="rerank", embedder=fake(), reranker=Rev())
        self.assertEqual(hits[0]["path"], "03_Resources/People/Sam.md")

    def test_project_filter_is_case_insensitive(self):
        for emb in (None, fake()):
            hits = core.search(self.con, "WordPress", mode="hybrid", project="mobile-app", embedder=emb)
            self.assertEqual([h["path"] for h in hits], ["01_Projects/Mobile-App/CLAUDE.md"])

    def test_one_long_note_does_not_fill_the_pool(self):
        write(self.vault, "05_Agents/Traces/by-project/Mobile-App/trace.md",
              "".join(f"# Mobile-App {i}\npigeon pigeon pigeon\n" for i in range(60)))
        core.index(self.con, self.vault, fake())
        for mode in ("bm25", "hybrid"):
            hits = core.search(self.con, "pigeon", k=10, mode=mode, embedder=fake())
            self.assertLessEqual({"05_Agents/Traces/by-project/Mobile-App/trace.md", "01_Projects/Mobile-App/CLAUDE.md"},
                                 {h["path"] for h in hits}, mode)
        ids = core.bm25(self.con, "pigeon", n=2)
        paths = {self.con.execute("select path from chunks where id=?", (i,)).fetchone()[0] for i in ids}
        self.assertEqual(len(paths), 2)
        with mock.patch.object(core, "BM25_CAP", 5):  # capped chunk pool holds < n notes: retried uncapped
            self.assertEqual(len(core.bm25(self.con, "pigeon", n=2)), 2)
        self.assertEqual(len(core.search(self.con, "pigeon colleague", k=3, mode="hybrid", embedder=fake())), 3)

    @needs_numpy
    def test_vector_cache_survives_unrelated_commits(self):
        reader = core.connect(self.db)
        first = core._vectors(reader)
        self.con.execute("insert or replace into meta values ('x', 'y')")
        self.con.commit()
        self.assertIs(core._vectors(reader), first)
        write(self.vault, "01_Projects/New/CLAUDE.md", "# New\nfresh\n")
        core.index(self.con, self.vault, fake())
        self.assertEqual(len(core._vectors(reader)[0]), len(first[0]) + 1)

    @needs_numpy
    def test_vector_cache_sees_reembedded_last_note(self):
        write(self.vault, "01_Projects/Zed/CLAUDE.md", "aaaa")
        core.index(self.con, self.vault, fake())
        reader = core.connect(self.db)
        old = core._vectors(reader)
        write(self.vault, "01_Projects/Zed/CLAUDE.md", "zzzzz")  # same chunk count, so the same (reused) id
        core.index(self.con, self.vault, fake())
        ids, _, _, mat = core._vectors(reader)
        self.assertEqual(list(ids), list(old[0]))
        row = mat[list(ids).index(max(ids))]
        self.assertEqual(int(np.argmax(row)), 25)  # 'z', not 'a'

    def test_bm25_skips_uncapped_rerun_when_pool_was_not_full(self):
        sqls = []
        self.con.set_trace_callback(sqls.append)
        try:
            out = core.bm25(self.con, "wordpress pigeon", n=50)
        finally:
            self.con.set_trace_callback(None)
        self.assertEqual(sum("with m as" in q for q in sqls), 1)
        with mock.patch.object(core, "BM25_CAP", -1):
            self.assertEqual(core.bm25(self.con, "wordpress pigeon", n=50), out)

    def test_project_column_is_indexed(self):
        names = {r[1] for r in self.con.execute("pragma index_list(chunks)")}
        self.assertLessEqual({"chunks_project", "chunks_vec"}, names)

    def test_query_with_fts_syntax_does_not_crash(self):
        core.search(self.con, 'who is "Sam" (AND) OR -x* :', mode="bm25")


FILLER = "\n".join(f"Line {i}: robot, purchasing, investors, roadmap, meeting, contract, prototype." for i in range(60))


class ExactNameTest(unittest.TestCase):
    """A short person note sharing one token ("Zoë") beat the long notes holding the full name."""

    HSH, WMR = "01_Projects/Humanoid-Skill-Hub/CLAUDE.md", "01_Projects/Robotics/CLAUDE.md"

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.vault = os.path.join(self.tmp, "vault")
        write(self.vault, "03_Resources/People/Zoe-Parker.md",
              "# Zoë Parker\nZoë Parker is a friend. Who is Zoë? Zoë is a colleague, Zoë is a photographer.\n")
        write(self.vault, "03_Resources/People/README.md",
              "# People\nWho is who: Zoë Parker, Sam, Kim, Alex. Zoë does photography.\n")
        write(self.vault, self.HSH, f"# Humanoid Skill Hub\n{FILLER}\nCo-founder: Zoë Müller (mechanical engineer).\n"
                                    f"{FILLER}\n")
        write(self.vault, self.WMR, f"# Robotics\n{FILLER}\nMechanics by Zoë Müller.\n{FILLER}\n")
        write(self.vault, "01_Projects/Odds-And-Ends/CLAUDE.md", "# Odds-And-Ends\nZoë and müller are apart here.\n")
        self.con = core.connect(os.path.join(self.tmp, "i.db"))
        core.index(self.con, self.vault, fake())

    def tearDown(self):
        self.con.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_full_name_ranks_first(self):
        class Fuzzy:  # a reranker that, like bge, likes the short person note
            def score(self, q, texts):
                return [1.0 if "Parker" in t else 0.0 for t in texts]
        for q in ("who is Zoë Müller", "Zoë Müller", "who is zoe muller", "who is ZOË MÜLLER?",
                  "What is Zoe Muller", "Zoe Muller"):
            for mode in ("bm25", "hybrid", "rerank"):
                hits = core.search(self.con, q, k=3, mode=mode, embedder=fake(), reranker=Fuzzy())
                self.assertIn(hits[0]["path"], {self.HSH, self.WMR}, (q, mode, [h["path"] for h in hits]))
                self.assertEqual({h["path"] for h in hits[:2]}, {self.HSH, self.WMR}, (q, mode))

    def test_name_inside_a_longer_question(self):
        for q in ("what does Zoë Müller do with robots", "Does Zoë Müller build mechanics", "Mechanics Zoë Müller"):
            hits = core.search(self.con, q, k=3, mode="bm25")
            self.assertIn(hits[0]["path"], {self.HSH, self.WMR}, q)

    def test_tokens_apart_do_not_count_as_the_name(self):
        self.assertEqual(core.phrases("who is Zoë Müller"), ["zoë müller"])
        hits = core.search(self.con, "Zoë Müller", k=5, mode="bm25")
        self.assertNotIn("01_Projects/Odds-And-Ends/CLAUDE.md", [h["path"] for h in hits[:2]])

    def test_phrases(self):
        self.assertEqual(core.phrases("who is the second co-founder for Humanoid Skill Hub"),
                         ["second co founder for humanoid skill hub", "humanoid skill hub"])
        self.assertEqual(core.phrases("who is Zoë"), [])  # one token: plain BM25 already covers it
        self.assertEqual(core.phrases("pigeon"), [])
