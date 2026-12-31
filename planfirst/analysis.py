"""Bounded stack hints from filenames and selected manifests, without running code.

Every scan walks the tree afresh. Only parsing results for recognized manifests
are cached by project, relative path and exact content; never dependency lists.
Commands are suggestions for review in the matching module's directory.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from .context import FD_WALK, READ_FLAGS, _allowed, _is_link

MAX_ENTRIES = 20_000
MAX_DEPTH = 20
MAX_FILE_BYTES = 256 * 1024
MAX_BYTES = 8 * 1024 * 1024
MAX_MANIFESTS = 1_024
MAX_KEYS = 12
SCHEMA = 1

_LANG = {
    "Python": "py pyi", "JavaScript": "js jsx mjs cjs", "TypeScript": "ts tsx mts cts",
    "Kotlin": "kt kts", "Java": "java", "Groovy": "groovy gradle", "Go": "go",
    "GDScript": "gd", "Rust": "rs", "C": "c h", "C++": "cc cpp cxx hpp",
    "C#": "cs", "Swift": "swift", "Ruby": "rb", "PHP": "php", "Lua": "lua",
    "Dart": "dart", "Shell": "sh bash zsh", "SQL": "sql", "Scala": "scala",
    "Vue": "vue", "Svelte": "svelte", "HTML": "html", "CSS": "css scss",
}
LANGUAGES = {ext: lang for lang, exts in _LANG.items() for ext in exts.split()}
TOOLS = {
    "build.gradle": "Gradle", "build.gradle.kts": "Gradle", "settings.gradle": "Gradle",
    "settings.gradle.kts": "Gradle", "gradlew": "Gradle", "pom.xml": "Maven",
    "cargo.toml": "Cargo", "go.mod": "Go", "package.json": "Node.js",
    "dockerfile": "Docker", "compose.yaml": "Docker Compose", "compose.yml": "Docker Compose",
    "docker-compose.yml": "Docker Compose", "docker-compose.yaml": "Docker Compose",
    "makefile": "Make", "cmakelists.txt": "CMake", "composer.json": "Composer",
    "gemfile": "Bundler", "pubspec.yaml": "Dart", "package.swift": "SwiftPM",
    "requirements.txt": "pip", "setup.py": "setuptools", "pytest.ini": "pytest",
    "pyproject.toml": "Python packaging", "pipfile": "Pipenv", "tox.ini": "tox",
}
FRAMEWORKS = {"androidmanifest.xml": "Android", "project.godot": "Godot", "manage.py": "Django"}
PY = {"django": "Django", "flask": "Flask", "fastapi": "FastAPI", "pytest": "pytest",
      "poetry": "Poetry", "setuptools": "setuptools", "hatchling": "Hatch", "uv": "uv"}
JS = {"react": "React", "next": "Next.js", "vue": "Vue", "nuxt": "Nuxt",
      "express": "Express", "@angular/core": "Angular", "react-native": "React Native",
      "svelte": "Svelte", "vite": "Vite", "jest": "Jest", "vitest": "Vitest"}
PARSE = {"package.json", "pyproject.toml", "requirements.txt", "pubspec.yaml",
         "build.gradle", "build.gradle.kts", "pom.xml", "go.mod", "cargo.toml",
         "composer.json", "gemfile"}
# Persist fixed numeric labels only. Changing this table requires a schema bump.
TAGS = sorted(set(PY.values()) | set(JS.values()) | {
    "Android", "Flutter", "Spring Boot", "Laravel", "Rails", "JUnit",
    "npm-test", "composer-test", "invalid", "Tokio", "Gin", "RSpec",
})
AUX_TOOLS = {"pytest", "Poetry", "setuptools", "Hatch", "uv", "Vite", "Jest",
             "Vitest", "JUnit", "RSpec"}
TEST_NAME = re.compile(r"(^test[_-]|^test$|[_-]tests?$|[._-]spec$|\.test$|Tests?$|^Test[A-Z])")


def _classify(name, raw):
    """Return only known tags. Non-JSON manifest matches are heuristic."""
    tags = set()
    try:
        text = raw.decode("utf-8-sig")
        if "\0" in text:
            return {"invalid"}
        if name in {"package.json", "composer.json"}:
            obj = json.loads(text)
            if not isinstance(obj, dict):
                return {"invalid"}
            js = name == "package.json"
            keys = ("dependencies", "devDependencies", "peerDependencies") if js else (
                "require", "require-dev")
            mapping = JS if js else {"laravel/framework": "Laravel"}
            for key in keys:
                deps = obj.get(key, {})
                if isinstance(deps, dict):
                    tags.update(tag for dep, tag in mapping.items() if dep in deps)
            scripts = obj.get("scripts")
            if isinstance(scripts, dict) and scripts.get("test"):
                tags.add("npm-test" if js else "composer-test")
            return tags
    except (ValueError, RecursionError):
        return {"invalid"}

    body = "\n".join(line.split("#", 1)[0] for line in text.casefold().splitlines())
    if name in {"requirements.txt", "pyproject.toml"}:
        for token, tag in PY.items():
            if re.search(r"(?<![\w-])" + token + r"(?![\w-])", body):
                tags.add(tag)
    elif name in {"pom.xml", "build.gradle", "build.gradle.kts"}:
        if "com.android." in body or "plugins.android." in body:
            tags.add("Android")
        if "springframework.boot" in body or "spring-boot" in body:
            tags.add("Spring Boot")
        if "junit" in body:
            tags.add("JUnit")
    elif name == "pubspec.yaml" and re.search(r"(?m)^\s*flutter\s*:", body):
        tags.add("Flutter")
    elif name == "gemfile":
        if re.search(r"gem\s+['\"]rails['\"]", body):
            tags.add("Rails")
        if "rspec" in body:
            tags.add("RSpec")
    elif name == "cargo.toml" and re.search(r"(?m)^\s*tokio\s*=", body):
        tags.add("Tokio")
    elif name == "go.mod" and "github.com/gin-gonic/gin" in body:
        tags.add("Gin")
    return tags


def _commands(tools, frameworks, names, tags, python_tests):
    hints = []
    if "pytest" in tools:
        hints.append("python3 -m pytest")
    elif python_tests:
        hints.append("python3 -m unittest discover -s tests" if "tests/" in names
                     else "python3 -m unittest discover")
    if "Gradle" in tools:
        hints.append("./gradlew test" if "gradlew" in names else "gradle test")
    if "Dart" in tools:
        hints.append("flutter test" if "Flutter" in frameworks else "dart test")
    for tool, cmd in (("Maven", "mvn test"), ("Cargo", "cargo test"), ("Go", "go test ./..."),
                      (".NET", "dotnet test"), ("SwiftPM", "swift test"),
                      ("RSpec", "bundle exec rspec"), ("tox", "tox")):
        if tool in tools:
            hints.append(cmd)
    for tag, cmd in (("npm-test", "npm test"), ("composer-test", "composer test")):
        if tag in tags:
            hints.append(cmd)
    return hints


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _cache_path(root, directory):
    # Never create a cache inside the project or follow a user-provided cache link.
    base = Path(os.path.abspath(directory))
    if base.resolve() != base or base == root or root in base.parents:
        raise ValueError("unsafe cache path")
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = base.lstat()
    if not stat.S_ISDIR(info.st_mode) or _is_link(info):
        raise ValueError("unsafe cache directory")
    if os.name == "posix" and (info.st_uid != os.geteuid() or info.st_mode & 0o022):
        raise ValueError("unsafe directory access")
    return base / ("analysis-" + _digest(os.fsencode(root)) + ".json")


def _load(path):
    info = path.lstat()
    if _is_link(info) or not stat.S_ISREG(info.st_mode) or info.st_size > 2_000_000:
        raise ValueError("invalid cache file")
    with os.fdopen(os.open(path, READ_FLAGS), "rb") as f:
        doc = json.loads(f.read(2_000_001))
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or doc.get("project") != path.stem:
        raise ValueError("cache mismatch")
    rows = doc.get("entries")
    if not isinstance(rows, dict) or len(rows) > MAX_MANIFESTS:
        raise ValueError("invalid cache")
    for value in rows.values():
        if (not isinstance(value, list) or len(value) != 2 or not isinstance(value[0], str)
                or not isinstance(value[1], list) or len(value[1]) > len(TAGS)
                or any(type(i) is not int or not 0 <= i < len(TAGS) for i in value[1])):
            raise ValueError("invalid cached classification")
    return rows


def _save(path, entries):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False,
                                         encoding="ascii") as f:
            temp = Path(f.name)
            json.dump({"schema": SCHEMA, "project": path.stem, "entries": entries}, f,
                      separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def analyze_project(root: Path, cache_dir: Path | None = None, *, refresh: bool = False) -> dict:
    """Scan a trusted tree. No disk state unless a separate cache dir is provided."""
    root = Path(root)
    try:
        info = root.lstat()
        if _is_link(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("Expected a directory, not a symlink")
        root = root.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("Invalid project directory") from exc

    cache = {"enabled": False, "hits": 0, "misses": 0, "status": "disabled"}
    path, old, current = None, {}, {}
    if cache_dir is not None:
        try:
            path = _cache_path(root, cache_dir)
            cache.update(enabled=True, status="refreshed" if refresh else "ok")
            if not refresh:
                old = _load(path)
        except FileNotFoundError:
            cache["status"] = "cold" if path else "unavailable"
        except (OSError, ValueError, RecursionError, RuntimeError):
            cache["status"] = "rebuilt" if path else "unavailable"

    langs = Counter()
    names, tags, tools, frameworks, issues = set(), set(), set(), set(), set()
    keys = []
    count = tests = size = entries = attempted = 0
    python_tests = False

    def inspect(file, parent_fd):
        nonlocal size, attempted
        attempted += 1
        if attempted > MAX_MANIFESTS or size >= MAX_BYTES:
            issues.add("manifest_limit")
            return
        fd = os.open(file.name if FD_WALK else file, READ_FLAGS, dir_fd=parent_fd)
        with os.fdopen(fd, "rb") as f:
            info = os.fstat(fd)
            cap = min(MAX_FILE_BYTES, MAX_BYTES - size)
            if not stat.S_ISREG(info.st_mode) or info.st_size > cap:
                issues.add("manifest_limit")
                return
            raw = f.read(cap + 1)
        size += len(raw)
        if len(raw) > cap:
            issues.add("manifest_limit")
            return
        key = _digest(os.fsencode(file.relative_to(root)))
        signature = _digest(raw)
        row = old.get(key)
        if row and row[0] == signature:
            cache["hits"] += 1
        else:
            cache["misses"] += 1
            row = [signature, sorted(TAGS.index(t) for t in _classify(file.name.casefold(), raw))]
        current[key] = row
        tags.update(TAGS[i] for i in row[1])

    def record(file, parent_fd):
        nonlocal count, tests, python_tests
        name = file.name.casefold()
        suffix = file.suffix[1:].casefold()
        relative = file.relative_to(root).as_posix()
        language = LANGUAGES.get(suffix)
        if language:
            langs[language] += 1
            dirs = set(relative.casefold().split("/")[:-1])
            if TEST_NAME.search(file.stem) or dirs.intersection({"test", "tests", "androidtest", "spec"}):
                tests += 1
                if language == "Python":
                    python_tests = True
                    if relative.startswith("tests/"):
                        names.add("tests/")
        special = suffix in {"csproj", "fsproj", "sln"}
        manifest = name in TOOLS or name in FRAMEWORKS or special
        if language or manifest:
            count += 1
        if not manifest:
            return
        names.add(name)
        if name in TOOLS:
            tools.add(TOOLS[name])
        if name in FRAMEWORKS:
            frameworks.add(FRAMEWORKS[name])
        if special:
            tools.add(".NET")
        if len(relative) <= 160 and re.fullmatch(r"[\w./ +@-]+", relative):
            keys.append(relative)
        if name in PARSE:
            inspect(file, parent_fd)

    def walk(folder, depth=0, parent_fd=None):
        nonlocal entries
        if depth > MAX_DEPTH or entries >= MAX_ENTRIES:
            issues.add("tree_limit")
            return
        fd = None
        try:
            if FD_WALK:
                arg = folder if parent_fd is None else folder.name
                fd = os.open(arg, READ_FLAGS | os.O_DIRECTORY, dir_fd=parent_fd)
            candidates = []
            with os.scandir(fd if FD_WALK else folder) as listing:
                for item in listing:
                    if entries >= MAX_ENTRIES:
                        issues.add("tree_limit")
                        break
                    entries += 1
                    if not _allowed(item.name):
                        continue
                    try:
                        meta = item.stat(follow_symlinks=False)
                        if _is_link(meta):
                            continue
                        if stat.S_ISDIR(meta.st_mode) or stat.S_ISREG(meta.st_mode):
                            candidates.append((stat.S_ISDIR(meta.st_mode), item.name))
                    except OSError:
                        issues.add("read_error")
            for directory, name in sorted(candidates):
                try:
                    if directory:
                        walk(folder / name, depth + 1, fd)
                    else:
                        record(folder / name, fd)
                except OSError:
                    issues.add("read_error")
        except OSError:
            issues.add("read_error")
        finally:
            if fd is not None:
                os.close(fd)

    walk(root)
    if path and (current != old or cache["status"] != "ok"):
        try:
            _save(path, current)
        except OSError:
            cache["status"] = "write_failed"

    tools.update(tags & AUX_TOOLS)
    frameworks.update(tags - AUX_TOOLS - {"invalid", "npm-test", "composer-test"})
    if "invalid" in tags:
        issues.add("invalid_manifest")
    if not tests:
        issues.add("no_test_files_detected")
    if not count:
        issues.add("no_recognized_files")
    keys.sort(key=lambda k: (k.count("/"), k))
    return {
        "files_scanned": count, "languages": dict(langs.most_common()),
        "frameworks": sorted(frameworks), "build_tools": sorted(tools),
        "test_files": tests, "test_commands": _commands(tools, frameworks, names, tags, python_tests),
        "key_files": keys[:MAX_KEYS], "issues": sorted(issues),
        "truncated": bool(issues & {"tree_limit", "manifest_limit", "read_error"}) or len(keys) > MAX_KEYS,
        "cache": cache,
    }
