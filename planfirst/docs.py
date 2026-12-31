"""Explicit offline indexing of trusted public documentation, never an MCP write tool."""
from contextlib import closing
from pathlib import Path
import os
import re
import sqlite3
import tempfile

MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_ENTRIES = 100_000
MAX_FILES = 20_000
MAX_PASSAGES = 150_000
CHUNK = 1800
APP_ID = 0x41504632

def _files(root):
    stack = [root]
    seen = 0
    while stack:
        path = stack.pop()
        with os.scandir(path) as items:
            for entry in items:
                seen += 1
                if seen > MAX_ENTRIES:
                    raise ValueError("Too many entries. Select a smaller documentation folder.")
                if entry.name.startswith('.') or entry.is_symlink():
                    continue
                p = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    if entry.name not in ('node_modules','venv','vendor','__pycache__'):
                        stack.append(p)
                elif p.suffix.lower() in {'.txt','.md','.rst'} and entry.is_file(follow_symlinks=False):
                    if 0 < entry.stat(follow_symlinks=False).st_size <= MAX_FILE:
                        yield p

def _clean(text):
    return ''.join(ch if ch.isprintable() else ' ' for ch in text)

def _chunks(body):
    start = 0
    while start < len(body):
        end = min(start + CHUNK, len(body))
        if end < len(body):
            nl = body.rfind('\n', start + CHUNK // 2, end)
            if nl != -1:
                end = nl + 1
        yield start, body[start:end]
        if end == len(body):
            break
        start = end - 100

def build_index(root: Path, database: Path) -> dict:
    """Publish a complete new snapshot next to the given database file, never overwrite."""
    if root.is_symlink() or not root.is_dir() or root.resolve().parent == root.resolve():
        raise ValueError("Choose a dedicated folder of trusted, shareable documents.")
    if database.exists() or database.is_symlink():
        raise FileExistsError("Choose a new .db file. The existing index was kept.")
    root = root.resolve()
    files = size = chunks = 0
    with tempfile.TemporaryDirectory(dir=database.parent) as work:
        stage = Path(work) / 'docs.db'
        stage.touch(mode=0o600)
        with closing(sqlite3.connect(stage)) as conn, conn:
            conn.execute(f'PRAGMA application_id={APP_ID}')
            conn.execute("CREATE VIRTUAL TABLE docs USING fts5(path UNINDEXED,offset UNINDEXED,body,tokenize='unicode61 remove_diacritics 2')")
            for path in _files(root):
                with path.open('rb') as src:
                    raw = src.read(MAX_FILE+1)
                if b'\0' in raw or len(raw)>MAX_FILE:
                    continue
                try:
                    text = raw.decode('utf-8-sig')
                except UnicodeDecodeError:
                    continue
                if not text.strip():
                    continue
                files += 1
                size += len(raw)
                if files>MAX_FILES or size>MAX_TOTAL:
                    raise ValueError("Index size limit. Choose a smaller folder.")
                relative = _clean(path.relative_to(root).as_posix())
                for offset,part in _chunks(text):
                    chunks += 1
                    if chunks>MAX_PASSAGES:
                        raise ValueError("Passage limit. Choose a smaller folder.")
                    conn.execute('INSERT INTO docs VALUES (?,?,?)',(relative,offset,_clean(part)))
            if not files:
                raise ValueError("No readable UTF-8 .txt, .md or .rst files.")
        os.link(stage,database)
    return {'files':files,'passages':chunks,'bytes':size}

def search_docs(database: Path, query: str, limit: int=3) -> list[dict]:
    if database.is_symlink() or not database.is_file():
        raise ValueError("Choose an existing local index created by Plan First.")
    tokens = re.findall(r'[^\W_]+',query[:300])
    if not tokens or len(tokens)>12 or len(query)>300:
        raise ValueError("Use 1–12 words, at most 300 characters.")
    expr = ' AND '.join(f'"{word}"' for word in tokens)
    uri = database.resolve().as_uri()+'?mode=ro&immutable=1'
    with closing(sqlite3.connect(uri,uri=True)) as conn:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        if conn.execute("PRAGMA application_id").fetchone()[0] != APP_ID:
            raise ValueError("Unrecognized index.")
        rows = conn.execute("""SELECT path,offset,snippet(docs,2,'','',' … ',30)
                FROM docs WHERE docs MATCH ? ORDER BY rank LIMIT ?""",
                (expr,max(1,min(5,limit))))
        return [dict(path=path[:300],offset=offset,text=_clean(text)[:500]) for path,offset,text in rows]
