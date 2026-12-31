"""Bounded, read-only Linux discovery. Matches are references, not diagnoses.

Never run man, dpkg or a shell. Discover titles from filenames only. A doc
directory is a hint that documentation exists, not proof a package is installed.
"""
from contextlib import contextmanager, suppress
from itertools import islice
import os
from pathlib import Path
import re
import stat
import zlib

_MAN = Path("/usr/share/man")
_DOC = Path("/usr/share/doc")
_STATUS = Path("/var/lib/dpkg/status")
_MAX_ENTRIES = 50_000  # per source, including the whole man section tree
_MAX_STATUS = 32 * 1024 * 1024
_PACKAGE = re.compile(r"[a-z0-9][a-z0-9.+-]{1,127}")
_PAGE = re.compile(r"([a-zA-Z0-9_+][a-zA-Z0-9_+.-]{0,126})\.([1-9ln][a-zA-Z0-9]{0,8})"
                   r"(?:\.(?:gz|bz2|xz|zst|lzma|Z))?")
_TERM = re.compile(r"[a-z0-9]+(?:[._+-][a-z0-9]+)*")


@contextmanager
def _directory(path: Path):
    """Walk each fixed absolute component without dereferencing symlinks."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open("/", flags)
    try:
        for part in path.parts[1:]:
            previous, fd = fd, os.open(part, flags, dir_fd=fd)
            os.close(previous)
        yield fd
    finally:
        os.close(fd)


def _entries(path: Path):
    with suppress(OSError), _directory(path) as fd, os.scandir(fd) as entries:
        yield from islice(entries, _MAX_ENTRIES)


def _pages():
    remaining = _MAX_ENTRIES
    for section in _entries(_MAN):
        if not re.fullmatch(r"man[1-9ln]", section.name):
            continue
        folder = _MAN / section.name
        for page in _entries(folder):
            if remaining <= 0:
                return
            remaining -= 1
            match = _PAGE.fullmatch(page.name)
            if match and match[2][0] == section.name[-1]:
                with suppress(OSError):
                    if page.is_file(follow_symlinks=False):
                        yield f"{match[1]}({match[2]})", ("", str(folder / page.name))


def _docs():
    for entry in _entries(_DOC):
        with suppress(OSError):
            if _PACKAGE.fullmatch(entry.name) and entry.is_dir(follow_symlinks=False):
                yield entry.name, ("", str(_DOC / entry.name))


def _packages():
    """Read only installed stanzas and their first Description lines."""
    with suppress(OSError), _directory(_STATUS.parent) as fd:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        mode = os.stat(_STATUS.name, dir_fd=fd, follow_symlinks=False).st_mode
        if not stat.S_ISREG(mode):
            return
        handle = os.open(_STATUS.name, flags, dir_fd=fd)
        with os.fdopen(handle, "rb") as stream:
            info = os.fstat(handle)
            if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_STATUS:
                return
            fields = {}
            remaining = _MAX_STATUS
            for _ in range(500_000):  # also cap malformed inputs with tiny lines
                line = stream.readline(65_537)
                remaining -= len(line)
                if len(line) > 65_536 or remaining < 0:
                    return
                if line in (b"", b"\n", b"\r\n"):
                    name = fields.get(b"Package", "")
                    status = fields.get(b"Status", "").split()
                    if _PACKAGE.fullmatch(name) and status[1:] == ["ok", "installed"]:
                        text = fields.get(b"Description", "")[:160]
                        summary = "".join(c if c.isprintable() else " " for c in text)
                        yield name, (" ".join(summary.split()), str(_STATUS))
                    if not line:
                        return
                    fields.clear()
                elif line.startswith((b"Package:", b"Status:", b"Description:")):
                    key, _, value = line.partition(b":")
                    fields[key] = value.strip().decode("utf-8", "replace")


def _inventory():
    if not (hasattr(os, "O_NOFOLLOW") and os.scandir in os.supports_fd
            and os.open in os.supports_dir_fd):
        return {}, {}
    packages = dict(_docs())
    packages.update(islice(_packages(), _MAX_ENTRIES))
    return dict(_pages()), packages


def local_stats() -> dict[str, int]:
    """Unique base-language man titles (including section) and package hints."""
    pages, packages = _inventory()
    return {"man_pages": len(pages), "packages": len(packages)}


def local_search(query: str, limit: int = 5) -> list[dict[str, str]]:
    """Return at most 20 local references, ranked by exact title then terms."""
    phrase = query[:256].strip().casefold()
    terms = list(dict.fromkeys(_TERM.findall(phrase)))[:8]
    if not terms or limit <= 0:
        return []

    pages, packages = _inventory()
    matches = []
    for kind, data in (("man", pages), ("package", packages)):
        for name, (summary, source) in data.items():
            title = name.partition("(")[0].casefold()
            desc = summary.casefold()
            score = 1000 if phrase == name.casefold() else 0
            for term in terms:
                if title == term:
                    score += 100
                elif len(term) >= 2 and term in title:
                    score += 15 if title.startswith(term) else 10
                elif len(term) >= 3 and term in desc:
                    score += 1
            if score:
                matches.append((-score, kind, name, summary, source))
    matches.sort()
    return [
        {"kind": kind, "name": name, "summary": summary, "source": source}
        for _, kind, name, summary, source in matches[:min(limit, 20)]
    ]


def _manual_text(raw: bytes) -> str:
    """Extract common roff text macros only. Never interpret requests or imports."""
    lines = []
    for line in raw.decode("utf-8", "replace").splitlines():
        line = line.strip()
        if line.startswith((".", "'")):
            tokens = line[1:].split(maxsplit=1)
            if len(tokens) < 2 or tokens[0] not in (
                    "SH", "SS", "B", "I", "BR", "BI", "IB", "IR", "RB", "RI",
                    "Sh", "Ss", "Nm", "Nd", "Em", "Sy", "IP"):
                continue
            line = tokens[1].strip('"')
        if line:
            lines.append(line)
    text = re.sub(r"\\f(?:[BIRP1-4]|\([A-Z]{2}|\[[A-Za-z0-9]{0,12}\])", "", " ".join(lines))
    text = text.replace(r"\-", "-").replace(r"\&", "").replace(r"\ ", " ")
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())


def manual_excerpt(name: str, section: int = 1, keyword: str = "") -> str:
    """Return up to 1,100 chars from a local plain or gzip manual. No shell."""
    if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_+][A-Za-z0-9_.+-]{0,126}", name)
            or type(section) is not int or not 1 <= section <= 9
            or not isinstance(keyword, str) or len(keyword) > 160
            or not hasattr(os, "O_NOFOLLOW") or os.open not in os.supports_dir_fd):
        return ""
    budget = 512 * 1024
    for suffix in ("", ".gz"):
        filename = f"{name}.{section}{suffix}"
        with suppress(OSError, zlib.error), _directory(_MAN / f"man{section}") as fd:
            mode = os.stat(filename, dir_fd=fd, follow_symlinks=False).st_mode
            if not stat.S_ISREG(mode):
                continue
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            with os.fdopen(os.open(filename, flags, dir_fd=fd), "rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    continue
                raw = stream.read(budget)
            if suffix:
                decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
                raw = decoder.decompress(raw, budget)
                if not decoder.eof and len(raw) < budget:
                    continue
            text = _manual_text(raw)
            hit = re.search(re.escape(keyword.strip()), text, re.IGNORECASE)
            if hit and text:
                start = max(0, min(hit.start() - 320, len(text) - 1100))
                return text[start:start + 1100].strip()
    return ""
