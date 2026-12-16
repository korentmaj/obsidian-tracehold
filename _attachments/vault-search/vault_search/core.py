"""Index + search over a folder of markdown notes: sqlite FTS5 (BM25) + dense vectors + RRF + optional rerank.

An embedder is any object with encode(texts, is_query=False) -> (n, d) array of L2-normalised rows and a
`name`; a reranker is any object with score(query, texts) -> list[float]. Both are optional: without them
search is plain BM25 and needs nothing outside the Python standard library. numpy is imported only for vectors.
"""
import hashlib
import os
import pathlib
import re
import sqlite3
import sys

# Dot folders (.git, .obsidian, .claude, .trash) are always skipped; add more folder names here.
EXCLUDE = {"node_modules"} | {d.strip() for d in os.environ.get("VAULT_SEARCH_EXCLUDE", "").split(",") if d.strip()}
# Imported chat history can be most of a vault. It gets vectors only for the first chunks of each note (topic +
# opening); the rest is still found by BM25.
ARCHIVE = "08_Knowledge/chatgpt/"
ARCHIVE_CAP = 3
HEADING = re.compile(r"^(#{1,6})\s+(.*)")

SCHEMA = """
create table if not exists meta(key text primary key, value text);
create table if not exists files(path text primary key, mtime real, size integer, sha1 text);
create table if not exists chunks(id integer primary key, path text, project text, heading text, text text, vec blob);
create index if not exists chunks_path on chunks(path);
create index if not exists chunks_project on chunks(project);
create index if not exists chunks_vec on chunks(id) where vec is not null;  -- cheap vector-cache key
create virtual table if not exists fts using fts5(
    heading, text, content='chunks', content_rowid='id', tokenize='unicode61 remove_diacritics 2');
create trigger if not exists chunks_ai after insert on chunks begin
    insert into fts(rowid, heading, text) values (new.id, new.heading, new.text); end;
create trigger if not exists chunks_ad after delete on chunks begin
    insert into fts(fts, rowid, heading, text) values ('delete', old.id, old.heading, old.text); end;
"""


def connect(db, readonly=False):
    if readonly:  # eval / inspection: never writes, never switches the journal mode
        return sqlite3.connect(f"{pathlib.Path(db).resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
    os.makedirs(os.path.dirname(os.path.abspath(db)), exist_ok=True)
    con = sqlite3.connect(db, check_same_thread=False, timeout=30)
    con.execute("pragma journal_mode=wal")  # readers (the server) never wait for an index run
    con.executescript(SCHEMA)
    return con


def reset(con):
    """Empty the index for index --full inside an open transaction: WAL readers (the server) keep seeing the old
    index until the following index() commits. (Swapping in a new file fails on Windows while the server has it
    open.) The transaction stays open on purpose; index() commits it."""
    con.executescript("begin; drop table if exists fts; drop table if exists chunks; drop table if exists files;"
                      " drop table if exists meta;" + SCHEMA)


def chunk(text, max_chars=1500):
    """Split markdown into (heading, text) chunks: one per heading section, long sections cut at line ends."""
    sections, heading, buf, fence = [], "", [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else HEADING.match(line)
        if m:
            sections.append((heading, buf))
            heading, buf = m.group(2).strip(), []
        buf.append(line)
    sections.append((heading, buf))

    out = []
    for heading, lines in sections:
        piece = ""
        for line in lines:
            while len(line) > max_chars:  # one giant line (minified json, base64): hard cut
                out.append((heading, line[:max_chars]))
                line = line[max_chars:]
            if piece and len(piece) + len(line) + 1 > max_chars:
                out.append((heading, piece))
                piece = ""
            piece = f"{piece}\n{line}" if piece else line
        out.append((heading, piece))
    return [(h, t.strip()) for h, t in out if t.strip()]


PROJECT_LINK = re.compile(r"^project:.*?01_Projects/([^/\]|\"]+)", re.M)


def project_of(rel, text=""):
    """Project folder of a note. Traces are stored flat, so theirs comes from the frontmatter link
    (project: "[[01_Projects/X/index]]")."""
    parts = rel.split("/")
    if parts[0] == "01_Projects" and len(parts) > 2:
        return parts[1]
    if parts[:3] == ["05_Agents", "Traces", "by-project"] and len(parts) > 4:
        return parts[3]
    if text.startswith("---"):
        m = PROJECT_LINK.search(text[:text.find("\n---", 3)])
        if m:
            return m.group(1).strip()
    return ""


def walk(vault):
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in EXCLUDE]
        for f in files:
            if f.endswith(".md"):
                full = os.path.join(root, f)
                yield os.path.relpath(full, vault).replace(os.sep, "/"), full


def _meta(con, key, value=None):
    if value is not None:
        con.execute("insert or replace into meta values (?, ?)", (key, value))
    row = con.execute("select value from meta where key=?", (key,)).fetchone()
    return row and row[0]


def _bump_vec_gen(con):
    """Mark the vector set as changed (vector-cache key). Random, not a counter: reset() drops meta, and a counter
    restarting at 1 could repeat a key the server still holds."""
    _meta(con, "vec_gen", os.urandom(8).hex())


def index(con, vault, embedder=None, batch=32, log=None):
    """Bring the index in line with the vault. Only new/changed files are re-chunked; vectors are computed
    for chunks that have none (so an index built without a model gets its vectors on the next run)."""
    if not os.path.isdir(vault):  # unmounted drive: keep the index instead of emptying it
        raise FileNotFoundError(f"vault not found: {vault}")
    known = {p: (m, s, h) for p, m, s, h in con.execute("select path, mtime, size, sha1 from files")}
    seen, changed = set(), 0
    for rel, full in walk(vault):
        try:
            st = os.stat(full)
            old = known.get(rel)
            if old and old[0] == st.st_mtime and old[1] == st.st_size:
                seen.add(rel)
                continue
            with open(full, "rb") as f:
                data = f.read()
        except FileNotFoundError:  # vanished mid-run (sync temp files): absent
            continue
        except OSError:  # locked mid-run: keep what we had, retry next run
            if rel in known:
                seen.add(rel)
            continue
        seen.add(rel)
        sha = hashlib.sha1(data).hexdigest()
        if not (old and old[2] == sha):
            con.execute("delete from chunks where path=?", (rel,))
            text = data.decode("utf-8-sig", "replace").replace("\r\n", "\n")
            project = project_of(rel, text)
            con.executemany("insert into chunks(path, project, heading, text) values (?, ?, ?, ?)",
                            [(rel, project, h, t) for h, t in chunk(text)])
            changed += 1
        con.execute("insert or replace into files values (?, ?, ?, ?)", (rel, st.st_mtime, st.st_size, sha))
    removed = set(known) - seen
    for rel in removed:
        con.execute("delete from chunks where path=?", (rel,))
        con.execute("delete from files where path=?", (rel,))
    if changed or removed:  # chunks (and their vectors) deleted; reinserted ones may reuse the same ids
        _bump_vec_gen(con)
    con.commit()
    if embedder is not None:
        embed_missing(con, embedder, batch, log)
    n = con.execute("select count(*) from chunks").fetchone()[0]
    return {"files": len(seen), "changed": changed, "removed": len(removed), "chunks": n}


def embed_missing(con, embedder, batch=32, log=None):
    import numpy as np
    name = getattr(embedder, "name", "")
    if _meta(con, "embed_model") != name:  # model switch: old vectors are in another space
        con.execute("update chunks set vec=null")
        _meta(con, "embed_model", name)
        _bump_vec_gen(con)
        con.commit()
    # own notes first, the imported archive last, so an interrupted run has the useful part done
    ids = [r[0] for r in con.execute(
        "select id from (select id, path, vec, row_number() over (partition by path order by id) rn from chunks)"
        " where vec is null and (substr(path, 1, ?) <> ? or rn <= ?)"
        " order by substr(path, 1, ?) = ?, id", (len(ARCHIVE), ARCHIVE, ARCHIVE_CAP, len(ARCHIVE), ARCHIVE))]
    for i in range(0, len(ids), batch):
        part = ids[i:i + batch]
        rows = con.execute(f"select id, path, text from chunks where id in ({','.join('?' * len(part))})",
                           part).fetchall()
        vecs = embedder.encode([f"{p}\n{t}" for _, p, t in rows])
        con.executemany("update chunks set vec=? where id=?",
                        [(np.asarray(v, dtype=np.float16).tobytes(), r[0]) for v, r in zip(vecs, rows)])
        _bump_vec_gen(con)
        con.commit()
        if log and (i // batch) % 50 == 0:
            log(f"embedded {i + len(part)}/{len(ids)}")


def fts_query(q):
    return " OR ".join(f'"{w}"' for w in re.findall(r"\w+", q.lower()))


# Leading question words are never part of a name ("who is Ada Lovelace" -> "Ada Lovelace"). English by default;
# add your own language with VAULT_SEARCH_QUESTION_WORDS="wer,ist,was".
FRAME = {"who", "what", "where", "when", "how", "why", "which", "is", "are", "was", "were", "the", "a", "an", "tell",
         "me", "about", "does", "do", "did", "can"} | {
    w.strip().lower() for w in os.environ.get("VAULT_SEARCH_QUESTION_WORDS", "").split(",") if w.strip()}


def phrases(q):
    """Exact phrases worth lifting: the question minus its frame, and every run of >= 2 adjacent capitalised words
    (a proper name inside a longer question). Lower case; FTS folds case and diacritics (Müller = MULLER)."""
    toks = list(re.finditer(r"\w+", q))
    while toks and toks[0].group().lower() in FRAME:
        toks.pop(0)
    runs, run, prev = [[t.group() for t in toks]], [], None
    for t in toks:
        if t.group()[0].isupper() and prev is not None and run and not q[prev.end():t.start()].strip():
            run.append(t.group())
        else:
            runs.append(run)
            run = [t.group()] if t.group()[0].isupper() else []
        prev = t
    runs.append(run)
    out = []
    # a capitalised sentence start glues onto the name ("Contact Ada Lovelace"): that run without it counts too
    lead = next((r for r in runs[1:] if r), [])
    lead = lead[1:] if toks and lead[:1] == [toks[0].group()] else []
    for r in runs + [lead]:
        ph = " ".join(r).lower()
        if len(r) >= 2 and ph not in out:
            out.append(ph)
    return out


BM25_CAP = 5000  # best chunks considered per query before grouping into notes


def bm25(con, q, n=50, project=None, expr=None):
    """Best-matching chunk id of each of the top `n` notes (one long note must not fill the pool)."""
    expr = expr or fts_query(q)
    if not expr:
        return []
    inner, args = "select rowid, bm25(fts, 2.0, 1.0) s from fts where fts match ?", [expr]
    if project:
        inner += " and +rowid in (select id from chunks where project = ?)"  # +: filter, not per-id FTS lookups
        args.append(project)
    # rank chunks inside FTS first, join chunks only for the best BM25_CAP of them (joining every match before the
    # group by was 2-4x slower on a 10k-note index). sqlite: a bare column next to min() comes from the row holding
    # the minimum. materialized: bm25() only works in the fts query itself, not in a flattened aggregate.
    sql = (f"with m as materialized (select c.id id, c.path path, s from ({inner} order by s limit ?) f"
           " join chunks c on c.id = f.rowid) select id, min(s), (select count(*) from m) from m group by path"
           " order by 2 limit ?")
    rows = con.execute(sql, args + [BM25_CAP, n]).fetchall()
    if len(rows) < n and rows and rows[0][2] >= BM25_CAP > 0:  # full pool held < n notes: more may exist, uncapped
        rows = con.execute(sql, args + [-1, n]).fetchall()
    return [r[0] for r in rows]


_vec_cache = {}


def _vectors(con):
    import numpy as np
    # brute-force cosine over all vectors in RAM; sqlite-vec/faiss above ~200k chunks
    # count + max id of embedded chunks + model + vec_gen (bumped by every write that deletes or sets vectors; ids
    # alone repeat when the last note is re-indexed): an index run's other commits do not reload it.
    key = con.execute("select count(*), max(id), (select value from meta where key = 'embed_model'),"
                      " (select value from meta where key = 'vec_gen') from chunks where vec is not null").fetchone()
    hit = _vec_cache.get(id(con))
    if hit and hit[0] == key:
        return hit[1]
    ids, paths, projects, vecs = [], [], [], []
    for i, path, p, v in con.execute("select id, path, project, vec from chunks where vec is not null"):
        ids.append(i)
        paths.append(path)
        projects.append(p)
        vecs.append(np.frombuffer(v, dtype=np.float16))
    data = (np.array(ids), paths, np.array(projects),
            np.vstack(vecs).astype(np.float32) if vecs else np.zeros((0, 1), np.float32))
    _vec_cache[id(con)] = (key, data)
    return data


def vector(con, qvec, n=50, project=None):
    """Most similar chunk id of each of the top `n` notes."""
    import numpy as np
    ids, paths, projects, mat = _vectors(con)
    if not len(ids):
        return []
    sims = mat @ np.asarray(qvec, dtype=np.float32)
    if project:
        sims = np.where(projects == project, sims, -np.inf)
    out, seen = [], set()
    for i in np.argsort(-sims):
        if len(out) == n or not np.isfinite(sims[i]):
            break
        if paths[i] not in seen:
            seen.add(paths[i])
            out.append(int(ids[i]))
    return out


def rrf_scores(lists, k=60):
    scores = {}
    for lst in lists:
        for rank, doc in enumerate(lst):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank + 1)
    return scores


def rrf(lists, k=60):
    s = rrf_scores(lists, k)
    return sorted(s, key=lambda d: -s[d])


def search(con, q, k=10, mode="hybrid", project=None, embedder=None, reranker=None, pool=30):
    """Notes, not chunks: BM25 top 50 notes (+ vector top 50 notes -> RRF over paths) -> optional rerank of the
    top `pool` notes on their best chunk -> top k."""
    if project:  # --project mobile-app finds Mobile-App
        row = con.execute("select project from chunks where project = ? collate nocase limit 1", (project,)).fetchone()
        project = row[0] if row else project
    pool_n = max(50, k)
    lists, used = [bm25(con, q, pool_n, project)], "bm25"
    # exact name / phrase: notes holding the whole phrase join the fusion and then outrank notes sharing one token.
    # only the phrase's top pool_n notes get the lift; a phrase in thousands of notes lifts the best 50
    exact = [bm25(con, q, pool_n, project, f'"{ph}"') for ph in phrases(q)]
    if mode != "bm25" and embedder is not None and _meta(con, "embed_model") == getattr(embedder, "name", ""):
        try:
            lists.append(vector(con, embedder.encode([q], is_query=True)[0], pool_n, project))
            used = "hybrid"
        except Exception as e:  # GPU OOM, model gone: BM25 still answers
            print(f"vault-search: vector search failed, BM25 only: {e}", file=sys.stderr)
    lists += exact
    cids = {c for lst in lists for c in lst}
    info = {r[0]: r[1:] for r in con.execute(  # rows deleted by a concurrent index run simply drop out
        f"select id, path, project, heading, text from chunks where id in ({','.join('?' * len(cids))})", list(cids))}
    best = {}  # path -> (rank, chunk id): the chunk from the list that ranks the note highest represents it
    for lst in lists:
        for rank, cid in enumerate(c for c in lst if c in info):
            path = info[cid][0]
            if path not in best or rank < best[path][0]:
                best[path] = (rank, cid)
    s = rrf_scores([[info[c][0] for c in lst if c in info] for lst in lists])
    tier = {}  # path -> number of exact phrases it holds
    for lst in exact:
        for p in {info[c][0] for c in lst if c in info}:
            tier[p] = tier.get(p, 0) + 1
    rows = []
    for path in sorted(s, key=lambda p: (-tier.get(p, 0), -s[p])):
        _, project_, heading, text = info[best[path][1]]
        rows.append({"path": path, "project": project_, "heading": heading, "text": text, "score": s[path],
                     "tier": tier.get(path, 0)})
    if mode == "rerank" and reranker is not None and rows:
        try:
            head = rows[:pool]
            for r, sc in zip(head, reranker.score(q, [f"{r['path']}\n{r['text']}" for r in head])):
                r["score"] = float(sc)
            rows = sorted(head, key=lambda r: (-r["tier"], -r["score"])) + rows[pool:]
            used = "rerank"
        except Exception as e:
            print(f"vault-search: rerank failed, fused order kept: {e}", file=sys.stderr)
    out = rows[:k]
    for r in out:
        r["mode"] = used
        del r["tier"]
        r["snippet"] = re.sub(r"\s+", " ", r.pop("text"))[:300]
    return out
