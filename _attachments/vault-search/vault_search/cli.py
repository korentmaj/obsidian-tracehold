"""vault-search "<query>" [--project X] [--k 10] [--json] [--mode bm25|hybrid|rerank]
vault-search index [--full] [--vectors]
vault-search mcp [--mode bm25|hybrid|rerank]     stdio MCP server for coding agents"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time

from . import core

MODES = ("bm25", "hybrid", "rerank")
EMBED = os.environ.get("VAULT_SEARCH_EMBED", "BAAI/bge-m3")
RERANK = os.environ.get("VAULT_SEARCH_RERANK", "BAAI/bge-reranker-v2-m3")


def warn(msg):
    print(f"vault-search: {msg}", file=sys.stderr, flush=True)


def default_vault():
    """Same order as the trace hooks: env AGENT_VAULT_PATH, ~/.agent-vault/config.json, ~/Documents/MyVault."""
    if os.environ.get("AGENT_VAULT_PATH"):
        return os.environ["AGENT_VAULT_PATH"]
    try:
        with open(os.path.join(os.path.expanduser("~"), ".agent-vault", "config.json"), encoding="utf-8-sig") as f:
            path = json.load(f).get("vaultPath")
        if path:
            return path
    except (OSError, ValueError) as e:
        if not isinstance(e, FileNotFoundError):
            warn(f"cannot read ~/.agent-vault/config.json: {e}")
    return os.path.join(os.path.expanduser("~"), "Documents", "MyVault")


def default_db(vault):
    """One index per vault, outside the vault (never synced or committed)."""
    if os.environ.get("VAULT_SEARCH_DB"):
        return os.environ["VAULT_SEARCH_DB"]
    key = hashlib.sha1(os.path.normcase(os.path.realpath(vault)).encode("utf-8")).hexdigest()[:12]
    return os.path.join(os.path.expanduser("~"), ".agent-vault", "search", f"{key}.db")


def _model_args(cpu):
    import torch
    cuda = torch.cuda.is_available() and not cpu
    return {"device": "cuda" if cuda else "cpu", "model_kwargs": {"dtype": torch.float16} if cuda else None}


class Embedder:
    def __init__(self, name=EMBED, cpu=False):
        from sentence_transformers import SentenceTransformer
        self.name = name
        self.m = SentenceTransformer(name, **_model_args(cpu))
        self.m.max_seq_length = 512
        self.e5 = "e5" in name.lower()  # e5 models want query:/passage: prefixes

    def encode(self, texts, is_query=False):
        if self.e5:
            texts = [("query: " if is_query else "passage: ") + t for t in texts]
        return self.m.encode(texts, batch_size=16, normalize_embeddings=True, convert_to_numpy=True,
                             show_progress_bar=False)


class Reranker:
    def __init__(self, name=RERANK, cpu=False):
        from sentence_transformers import CrossEncoder
        self.m = CrossEncoder(name, max_length=512, **_model_args(cpu))

    def score(self, q, texts):
        return self.m.predict([(q, t) for t in texts], batch_size=16, show_progress_bar=False).tolist()


def load_models(mode, cpu=False):
    emb = rr = None
    if mode == "bm25":
        return emb, rr
    try:
        emb = Embedder(cpu=cpu)
        if mode == "rerank":
            rr = Reranker(cpu=cpu)
    except Exception as e:  # not installed, no GPU memory, no network for the first download
        warn(f"models unavailable ({e.__class__.__name__}: {e}); BM25 only")
    return emb, rr


def refresh(con, vault, embedder=None):
    """Incremental index before a search. Another process holding the write lock is fine: search what is there."""
    try:
        core.index(con, vault)
        if embedder is not None:
            core.embed_missing(con, embedder)
    except sqlite3.OperationalError as e:
        if "locked" not in str(e):
            raise
        con.rollback()
        warn("index busy in another process; searching the last version")
    except RuntimeError as e:  # GPU out of memory: the BM25 part is committed, vectors wait for the next run
        con.rollback()
        warn(f"embedding stopped: {e}")


def cmd_index(args):
    con = core.connect(args.db)
    emb = load_models("hybrid", args.cpu)[0] if args.vectors else None
    t = time.time()
    if args.full:
        core.reset(con)
    stats = core.index(con, args.vault)
    if emb is not None:
        core.embed_missing(con, emb, 32, warn)
    missing = con.execute("select count(*) from chunks where vec is null").fetchone()[0]
    print(json.dumps({**stats, "without_vector": missing, "seconds": round(time.time() - t, 1), "db": args.db}))


def cmd_query(args):
    if not args.query.strip():
        sys.exit("vault-search: empty query")
    if args.k < 1:
        sys.exit("vault-search: --k must be >= 1")
    con = core.connect(args.db)
    emb, rr = load_models(args.mode, args.cpu)
    if not args.no_refresh:
        refresh(con, args.vault)
    if emb is not None and not con.execute("select 1 from chunks where vec is not null limit 1").fetchone():
        warn("no vectors yet; run `index --vectors` once. BM25 only")
    hits = core.search(con, args.query, args.k, args.mode, args.project, emb, rr)
    if args.project and not hits:
        warn(f"no hits in project {args.project!r}; check the folder name under 01_Projects or drop --project")
    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=1))
        return
    for h in hits:
        head = f"  # {h['heading']}" if h["heading"] else ""
        print(f"{h['path']}{head}\n    {h['snippet'][:200]}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="vault-search", usage=__doc__)
    p.add_argument("--vault", help="vault folder (default: AGENT_VAULT_PATH, then ~/.agent-vault/config.json)")
    p.add_argument("--db", help="index file (default: one per vault in ~/.agent-vault/search/)")
    p.add_argument("--cpu", action="store_true", help="never use the GPU")
    command = argv[0] if argv[:1] in (["index"], ["mcp"]) else "query"
    if command == "index":
        p.add_argument("--full", action="store_true", help="rebuild from scratch")
        p.add_argument("--vectors", action="store_true", help="also compute embeddings (needs the optional packages)")
    else:
        p.add_argument("--mode", choices=MODES, default=os.environ.get("VAULT_SEARCH_MODE", "bm25"))
    if command == "query":
        p.add_argument("query")
        p.add_argument("--project")
        p.add_argument("--k", type=int, default=10)
        p.add_argument("--json", action="store_true")
        p.add_argument("--no-refresh", action="store_true", help="search the index as it is")
    args = p.parse_args(argv if command == "query" else argv[1:])
    args.vault = os.path.abspath(os.path.expanduser(args.vault or default_vault()))
    if sqlite3.sqlite_version_info < (3, 35):
        sys.exit(f"vault-search: needs SQLite 3.35+, this Python has {sqlite3.sqlite_version}; use a newer Python")
    if not os.path.isdir(args.vault):
        sys.exit(f"vault-search: vault not found: {args.vault} (use --vault or AGENT_VAULT_PATH)")
    args.db = args.db or default_db(args.vault)
    if command == "mcp":
        from .mcp import serve
        serve(args)
        return
    try:
        (cmd_index if command == "index" else cmd_query)(args)
    except sqlite3.OperationalError as e:
        if "locked" not in str(e):
            raise
        sys.exit("vault-search: index busy in another process; try again")


if __name__ == "__main__":
    main()
