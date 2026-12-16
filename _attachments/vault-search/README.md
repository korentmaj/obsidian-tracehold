# Vault search + MCP server

Full-text search over your vault, and a small MCP server so coding agents can use it. Python standard library only:
nothing to `pip install`. The vault is only read, never written.

Needs Python 3.9+ with SQLite 3.35+ (any Python from the last few years).

## Use it from an agent (MCP)

`setup.ps1 -WithSearch` or `WITH_SEARCH=1 ./setup.sh` copies this folder to `~/.agent-vault/vault-search/` and
registers the server. By hand, with Claude Code:

```bash
claude mcp add --scope user agent-vault -- python3 ~/.agent-vault/vault-search/vault-search.py mcp
```

Codex (`~/.codex/config.toml`, absolute paths):

```toml
[mcp_servers.agent-vault]
command = "python3"
args = ["/home/you/.agent-vault/vault-search/vault-search.py", "mcp"]
```

| Tool | What it returns |
|------|-----------------|
| `search_vault(query, project?, limit?)` | Best notes: path, project, heading, snippet |
| `read_note(path, offset?)` | One note, 20,000 characters at a time |
| `recent_traces(project?, limit?)` | Newest agent sessions, newest first |

`read_note` opens only `.md` files inside the vault. Paths that leave it (`..`, absolute paths, symlinks) and dot
folders are refused.

## Use it from a terminal

```bash
python3 vault-search.py "why did we pick postgres"            # updates the index, then searches
python3 vault-search.py "pricing" --project Mobile-App --json
python3 vault-search.py index --full                          # rebuild from scratch
```

The vault is found like the trace hooks find it: `--vault`, then `AGENT_VAULT_PATH`, then
`~/.agent-vault/config.json`, then `~/Documents/MyVault`.

## How it works

- Each Markdown heading section is one chunk in an SQLite FTS5 table, ranked with BM25. Results are notes, not chunks.
- Accents and case do not matter: `muller` finds `Müller`.
- A note with the exact phrase or full name you typed ranks above notes that share only one of the words.
- The index updates itself before every search; only new and changed files are read again. It lives in
  `~/.agent-vault/search/`, one file per vault.
- On an 11,500-note vault the first index took 91 s and 400 MB of disk, a search from the terminal about 3 s.

## Optional: semantic search

BM25 finds words. To also find notes that say the same thing in other words, add embeddings. The default model is
a ~2 GB download and wants a GPU: on a desktop CPU it took about 1.5 s per chunk (8 minutes for this template vault).
Without a GPU, set `VAULT_SEARCH_EMBED` to a smaller sentence-transformers model.

```bash
pip install -r requirements-vectors.txt
python3 vault-search.py index --vectors
python3 vault-search.py "how do we keep customers" --mode hybrid    # or --mode rerank
```

For the MCP server, add `--mode hybrid` after `mcp`, and use the Python that has these packages. If the model cannot
load, search falls back to BM25 and says so on stderr.

## Settings (environment)

| Variable | Default | |
|---|---|---|
| `VAULT_SEARCH_DB` | one per vault | Index file |
| `VAULT_SEARCH_MODE` | `bm25` | `bm25`, `hybrid` or `rerank` |
| `VAULT_SEARCH_EXCLUDE` | | Extra folder names to skip, comma-separated |
| `VAULT_SEARCH_QUESTION_WORDS` | | Question words in your language (`wer,ist,was`), so "wer ist Ada Lovelace" is read as the name |
| `VAULT_SEARCH_EMBED` / `VAULT_SEARCH_RERANK` | `BAAI/bge-m3` / `BAAI/bge-reranker-v2-m3` | Models |

## Tests

```bash
cd _attachments/vault-search && python3 -m unittest
```
