"""Small, read-only literal search over an explicitly selected source tree."""

from __future__ import annotations

import os
from pathlib import Path
import re
import stat

MAX_FILE_BYTES = 512 * 1024
MAX_BYTES = 32 * 1024 * 1024
MAX_ENTRIES = 20_000
MAX_FILES = 2_000
MAX_DEPTH = 20
MAX_OUTPUT = 12_000

SOURCE = frozenset("""
.py .pyi .rs .go .java .kt .kts .gradle .groovy .js .ts .jsx .tsx .mjs .cjs
.cs .fs .cpp .cc .c .hpp .h .swift .m .mm .php .rb .lua .gd .dart .scala .sql
.sh .bash .zsh .ps1 .pl .ex .exs .erl .hs .clj .r .zig .html .css .scss .vue
.svelte .xml .json .yaml .yml .toml .md .rst .cmake .proto .gdshader
""".split())
SKIP = frozenset("""
vendor node_modules bower_components dist build target out bin obj coverage
cache venv env virtualenv site-packages __pycache__ third_party third-party
generated fixtures snapshots android-sdk tmp logs __snapshots__
""".split())
PRIVATE_NAME = re.compile(
    r"secret|credential|password|private[-_]?key|api[-_]?key|access[-_]?token|"
    r"keystore|keyring|id_rsa|service[-_]?account|kubeconfig|auth\.json|"
    r"\.min\.|(?:^|[_.-])lock[_.-]|package-lock|^google-services\.json"
)
# Deliberately omit the whole suspicious line, including surrounding punctuation.
SENSITIVE = re.compile(
    r"(?:passw(?:or)?d|pwd|secret|access[-_]?key|api[-_]?key|token|"
    r"auth(?:orization)?|cookie|private[-_]?key|client[-_]?key|connectionstring)"
    r"[\w.\-\"']{0,24}\s*[:=]|"
    r"(?:bearer|basic)\s+[\w+/.-]{6,}|://[^/\s]{1,500}@|"
    r"(?:gh[pousr]_|github_pat_|sk-|xox[baprs]-|AKIA|AIza|glpat-)[\w-]{12,}|"
    r"eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{6,}",
    re.IGNORECASE,
)
PEM = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
# On POSIX open every child relative to its already-open parent, no symlink hops.
FD_WALK = (os.open in os.supports_dir_fd and os.scandir in os.supports_fd
           and hasattr(os, "O_NOFOLLOW"))
READ_FLAGS = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
              getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))


def _is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _allowed(name):
    clean = name.casefold()
    return (name.isprintable() and not name.startswith(".") and clean not in SKIP
            and not PRIVATE_NAME.search(clean) and not SENSITIVE.search(name))


def _source(name):
    name = name.casefold()
    return (Path(name).suffix in SOURCE or
            name in {"makefile", "dockerfile", "cmakelists.txt", "gemfile"})


def _line(raw):
    if SENSITIVE.search(raw):
        return None
    if not raw.isprintable():
        return "".join(c if c.isprintable() else " " for c in raw)
    return raw


def _clip(line, pos, length, budget):
    if len(line) <= budget:
        return line
    # Preserve the actual hit rather than returning the start of a minified line.
    start = min(max(0, pos - max(0, budget - length) // 2), len(line) - budget)
    return line[start:start + budget]


def search_context(root: Path, query: str, max_chars: int = 2400, *, focus: bool = False) -> dict:
    """Find exact, case-insensitive substrings with one neighboring line.

    Set focus for single-line facts. It omits all non-matching neighbors.
    Reads UTF-8 source only. Redaction is heuristic, not a permission boundary.
    Choose an authorized tree free of private data. Limits/skips can make
    results incomplete. Counts cover decoded source, not model tokens.
    """
    root = Path(root)
    try:
        info = root.lstat()
    except OSError as exc:
        raise ValueError("Invalid source directory") from exc
    if not stat.S_ISDIR(info.st_mode) or _is_link(info):
        raise ValueError("Expected a directory, not a symlink")
    if not isinstance(query, str) or not query.strip() or len(query) > 256 or not query.isprintable():
        raise ValueError("Use a nonempty printable query of at most 256 characters")
    if type(max_chars) is not int or max_chars < 1:
        raise ValueError("max_chars must be a positive integer")
    needle = re.compile(re.escape(query), re.IGNORECASE)
    remaining = min(MAX_OUTPUT, max_chars)
    output = []
    attempted = files = chars = entries = size = 0
    truncated = done = False

    def collect(label, text):
        nonlocal remaining, truncated, done
        lines = text.splitlines()
        radius = 0 if focus else 1
        last = -1
        for index, raw in enumerate(lines):
            if not needle.search(raw):
                continue
            line = _line(raw)
            if line is None:
                continue
            hit = needle.search(line)
            if not hit:
                continue
            for i in range(max(last + 1, index - radius), min(index + radius + 1, len(lines))):
                prefix = f"{label}:{i + 1}: "
                content = _line(lines[i])
                if content is None:
                    content = "[redacted]"
                room = remaining - len(prefix) - bool(output)
                if i < index and room < len(content) + len(prefix) + len(query) + 2:
                    truncated = True
                    continue
                if room < 1:
                    truncated = done = True
                    return
                found = needle.search(content)
                snippet = _clip(content, found.start() if found else 0, len(query),
                                min(room, 500))
                if len(snippet) < len(content):
                    truncated = True
                remaining = room - len(snippet)
                output.append(prefix + snippet)
                last = i
                if not remaining:
                    truncated = done = True
                    return

    def read_file(path, parent_fd):
        nonlocal attempted, files, size, chars, truncated, done
        if attempted >= MAX_FILES or size >= MAX_BYTES:
            truncated = done = True
            return
        attempted += 1
        descriptor = os.open(path.name if FD_WALK else path, READ_FLAGS, dir_fd=parent_fd)
        with os.fdopen(descriptor, "rb") as stream:
            file_info = os.fstat(descriptor)
            if not stat.S_ISREG(file_info.st_mode):
                return
            cap = min(MAX_FILE_BYTES, MAX_BYTES - size)
            if file_info.st_size > cap:
                truncated = True
                return
            data = stream.read(cap + 1)
        size += len(data)
        if len(data) > cap:
            truncated = True
            return
        if b"\0" in data:
            return
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return
        files += 1
        chars += len(text)
        if not PEM.search(text):
            collect(path.relative_to(root).as_posix(), text)

    def visit(path, depth, parent_fd=None):
        nonlocal entries, truncated
        if done or entries >= MAX_ENTRIES or depth > MAX_DEPTH:
            truncated = True
            return
        fd = None
        try:
            if FD_WALK:
                fd = os.open(path if parent_fd is None else path.name,
                             READ_FLAGS | os.O_DIRECTORY, dir_fd=parent_fd)
            candidates = []
            with os.scandir(fd if FD_WALK else path) as listing:
                for item in listing:
                    if entries >= MAX_ENTRIES:
                        truncated = True
                        break
                    entries += 1
                    if not _allowed(item.name):
                        continue
                    try:
                        info = item.stat(follow_symlinks=False)
                        if _is_link(info):
                            continue
                        if stat.S_ISDIR(info.st_mode):
                            candidates.append((item.name, True))
                        elif stat.S_ISREG(info.st_mode) and _source(item.name):
                            candidates.append((item.name, False))
                    except OSError:
                        truncated = True
            for name, folder in sorted(candidates):
                if done:
                    break
                try:
                    if folder:
                        visit(path / name, depth + 1, fd)
                    else:
                        read_file(path / name, fd)
                except OSError:
                    truncated = True
        except OSError:
            truncated = True
        finally:
            if fd is not None:
                os.close(fd)

    visit(root, 0)
    return {"text": "\n".join(output), "files_scanned": files,
            "chars_scanned": chars, "truncated": truncated}
