"""Local failure gate for participating callers. No command is ever executed here."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time
import unicodedata

RETENTION = 24 * 60 * 60
LIMIT = 2
MAX_ROWS = 512
_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_TIME = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b")
_PID = re.compile(r"\bpid\s*[=:]\s*\d+\b", re.I)


def project_root(path: Path) -> Path:
    path = Path(path)
    if path.is_symlink() or not path.is_dir():
        raise ValueError("Geçerli bir proje klasörü seç / Choose a project directory.")
    root = path.resolve()
    if root in (root.parent, Path.home().resolve()):
        raise ValueError("Proje için ayrı bir klasör seç / Choose a dedicated project folder.")
    return root


def state_base(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path).expanduser().absolute()
    xdg = Path(os.environ.get("XDG_STATE_HOME", ""))
    return (xdg if xdg.is_absolute() else Path.home() / ".local" / "state") / "atasoy-plan-first"


def _digest(*values: str) -> str:
    data = json.dumps(values, ensure_ascii=True, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def _identity(text: str) -> str:
    # Keep process exit codes, ports, line numbers and paths significant.
    text = _ANSI.sub("", text)
    text = _TIME.sub(" ", text)
    text = _PID.sub("pid", text)
    return " ".join(unicodedata.normalize("NFC", text).split())


def _db_path(base: Path, root: Path, write: bool) -> Path:
    folder = base / "retries"
    if base.is_symlink() or folder.is_symlink() or folder.resolve().is_relative_to(root):
        raise ValueError("Durum klasörü proje dışında olmalı / Keep state outside the project.")
    if write:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.exists():
        info = folder.lstat()
        if not stat.S_ISDIR(info.st_mode) or (os.name == "posix" and
                (info.st_uid != os.getuid() or info.st_mode & 0o077)):
            raise ValueError("Özel bir durum klasörü seç / Select private state storage.")
    db = folder / "failures-v1.sqlite"
    if db.is_symlink() or (db.exists() and (not db.is_file() or db.stat().st_nlink != 1)):
        raise ValueError("Geçersiz durum dosyası / Invalid state file.")
    return db


def _result(count: int, lang: str) -> dict:
    tr = lang == "tr"
    if count >= LIMIT:
        note = ("Dur. Aynı hata iki kez oluştu. İlk ilgili günlük satırını incele. "
                "Yeni bulgu olmadan aynı işlemi yineleme. Başka bir nedeni sına."
                if tr else "Stop. The same failure occurred twice. Check the first relevant log "
                "line and test a different hypothesis before retrying.")
    elif count == 1:
        note = ("İlk hata kaydedildi. Yeniden denemeden önce nedenini kontrol et."
                if tr else "First failure recorded. Check its cause before retrying.")
    else:
        note = ("Bu adım için tekrar engeli yok." if tr else "No repeat block for this step.")
    return {"blocked": count >= LIMIT, "failures": count, "threshold": LIMIT, "message": note}


def retry_guard(root: Path, state_dir: Path | None, action: str, event: str = "check",
                error: str = "", evidence: str = "", lang: str = "tr") -> dict:
    """Record two consecutive identical failures for one project, action and evidence tag."""
    root = project_root(root)
    if event not in ("check", "fail", "success") or lang not in ("tr", "en"):
        raise ValueError("Geçersiz olay veya dil / Invalid event or language.")
    if not action.strip() or len(action) > 512 or len(evidence) > 500 or len(error) > 8192:
        raise ValueError("Adımı ve hatayı kısalt / Use a short action and error.")
    if (event == "fail" and not _identity(error)) or (event != "fail" and error):
        raise ValueError("Yalnız fail olayı hata metni ister / Only fail needs error text.")
    key = _digest(str(root), action.strip(), evidence.strip())
    db = _db_path(state_base(state_dir), root, event == "fail")
    if event != "fail" and not db.exists():
        return _result(0, lang)

    now = int(time.time())
    mode = "ro" if event == "check" else ("rwc" if event == "fail" else "rw")
    uri = db.as_uri() + "?mode=" + mode
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as conn, conn:
        conn.execute("PRAGMA trusted_schema=OFF")
        if event != "check":
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""CREATE TABLE IF NOT EXISTS retries (
                step TEXT PRIMARY KEY, signature TEXT NOT NULL,
                failures INTEGER NOT NULL, changed INTEGER NOT NULL)""")
            conn.execute("DELETE FROM retries WHERE changed <= ?", (now - RETENTION,))
        if event == "success":
            conn.execute("DELETE FROM retries WHERE step=?", (key,))
            return _result(0, lang)
        row = conn.execute("""SELECT signature, failures FROM retries
                              WHERE step=? AND changed > ?""", (key, now - RETENTION)).fetchone()
        count = row[1] if row else 0
        if event == "fail" and count < LIMIT:
            sig = _digest(_identity(error))
            count = count + 1 if row and row[0] == sig else 1
            conn.execute("INSERT OR REPLACE INTO retries VALUES (?, ?, ?, ?)",
                         (key, sig, count, now))
            conn.execute("""DELETE FROM retries WHERE rowid IN
                (SELECT rowid FROM retries ORDER BY changed DESC, rowid DESC LIMIT -1 OFFSET ?)""",
                         (MAX_ROWS,))
        return _result(count, lang)
