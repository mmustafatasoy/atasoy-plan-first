import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from planfirst import analysis
from planfirst.analysis import analyze_project


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "my-project"
        self.root.mkdir()
        self.cache = self.base / "cache"

    def write(self, path, contents=""):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(contents, encoding="utf8")
        return file

    def scan(self, **kwargs):
        return analyze_project(self.root, self.cache, **kwargs)

    def test_mixed_tree_static_facts(self):
        self.write("pyproject.toml", 'dependencies = ["fastapi", "pytest"]')
        self.write("src/main.py")
        self.write("tests/test_main.py")
        self.write("web/package.json", '{"dependencies":{"react":"19"},"scripts":{"test":"do-not-run"}}')
        self.write("web/src/root.tsx")
        self.write("web/src/root.spec.ts")
        self.write("Dockerfile", "FROM python")
        self.write("compose.yaml")
        self.write("gradlew")
        self.write("app/build.gradle.kts", 'plugins { id("com.android.application") }')
        self.write("app/src/test/kotlin/UserTest.kt")
        self.write("app/src/main/AndroidManifest.xml")
        self.write("game/project.godot")
        self.write("game/player.gd")
        result = analyze_project(self.root)
        self.assertFalse(result["cache"]["enabled"])
        self.assertFalse(self.cache.exists())
        self.assertEqual(result["test_files"], 3)
        self.assertEqual(result["languages"]["Python"], 2)
        self.assertEqual(result["languages"]["TypeScript"], 2)
        self.assertEqual(result["languages"]["GDScript"], 1)
        self.assertTrue({"FastAPI", "Android", "Godot", "React"} <= set(result["frameworks"]))
        self.assertTrue({"Docker", "Gradle"} <= set(result["build_tools"]))
        self.assertTrue({"python3 -m pytest", "./gradlew test", "npm test"}
                        <= set(result["test_commands"]))
        self.assertIn("web/package.json", result["key_files"])
        self.assertNotIn("do-not-run", json.dumps(result))
        self.assertFalse(result["truncated"])

    def test_cache_hits_edit_same_timestamp_delete_and_add(self):
        manifest = self.write("package.json", '{"dependencies":{"react":"1"}}')
        self.write("pyproject.toml", 'dependencies = ["Django"]')
        self.write("tests/test_main.py")
        first = self.scan()
        self.assertEqual(first["cache"]["misses"], 2)
        self.assertEqual(first["cache"]["hits"], 0)
        self.assertIn("React", first["frameworks"])
        with patch.object(analysis, "_classify", side_effect=AssertionError("unexpected reparse")):
            self.assertEqual(self.scan()["cache"]["hits"], 2)
        before = manifest.stat()
        self.write("package.json", '{"dependencies":{"other":"1"}}')
        os.utime(manifest, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.write("Cargo.toml")
        (self.root / "tests/test_main.py").unlink()
        result = self.scan()
        self.assertNotIn("React", result["frameworks"])
        self.assertIn("Cargo", result["build_tools"])
        self.assertEqual(result["test_files"], 0)
        self.assertEqual(result["cache"]["hits"], 1)
        self.assertIn("no_test_files_detected", result["issues"])
        (self.root / "pyproject.toml").unlink()
        self.assertNotIn("Django", self.scan()["frameworks"])
        self.assertEqual(self.scan(refresh=True)["cache"]["hits"], 0)

    def test_project_isolation_and_privacy(self):
        self.write("localteam/package.json",
                   '{"name":"internal-domain","scripts":{"test":"send secrets"},'
                   '"dependencies":{"react":"secret-value","private-package":"1"}}')
        first = self.scan()
        self.assertNotIn("internal-domain", json.dumps(first))
        other = self.base / "other"
        other.mkdir()
        (other / "package.json").write_text('{"dependencies":{"vue":"3"}}')
        second = analyze_project(other, self.cache)
        self.assertIn("Vue", second["frameworks"])
        self.assertNotIn("React", second["frameworks"])
        files = list(self.cache.glob("*.json"))
        self.assertEqual(len(files), 2)
        for file in files:
            body = file.read_text()
            for value in ("internal-domain", "localteam", "react", "vue", "package.json",
                          "secret-value", "send secrets", "private-package", "my-project"):
                self.assertNotIn(value, body)
            if os.name == "posix":
                self.assertEqual(file.stat().st_mode & 0o077, 0)

    def test_invalid_cache_recovery_and_atomic_write_failures(self):
        self.write("package.json", '{"devDependencies":{"next":"13"}}')
        self.scan()
        file = next(self.cache.glob("*.json"))
        for bad in ("[", "false", '{"schema":-1,"entries":[]}', '[[[[]]]]'):
            file.write_text(bad)
            result = self.scan()
            self.assertEqual(result["cache"]["hits"], 0)
            self.assertIn("Next.js", result["frameworks"])
            self.assertEqual(self.scan()["cache"]["hits"], 1)
        previous = file.read_bytes()
        self.write("package.json", '{"dependencies":{"react":"19"}}')
        with patch.object(analysis.os, "replace", side_effect=PermissionError):
            updated = self.scan()
        self.assertIn("React", updated["frameworks"])
        self.assertEqual(updated["cache"]["status"], "write_failed")
        self.assertEqual(file.read_bytes(), previous)
        self.assertEqual(list(self.cache.iterdir()), [file])

    def test_symlinks_generated_files_and_cache_inside_root(self):
        for name in ("vendor", ".hidden", "node_modules", "target", "secrets", "build"):
            self.write(name + "/x.py")
        self.write("visible.py")
        external = self.base / "external"
        external.mkdir()
        (external / "package.json").write_text('{"dependencies":{"react":"19"}}')
        try:
            (self.root / "package.json").symlink_to(external / "package.json")
            (self.root / "nested").symlink_to(external, target_is_directory=True)
            self.cache.symlink_to(external, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks unavailable")
        result = self.scan()
        self.assertEqual(result["languages"], {"Python": 1})
        self.assertNotIn("React", result["frameworks"])
        self.assertFalse(result["cache"]["enabled"])
        self.assertEqual(len(list(external.iterdir())), 1)
        unsafe = self.root / "internal"
        self.assertFalse(analyze_project(self.root, unsafe)["cache"]["enabled"])
        self.assertFalse(unsafe.exists())
        with self.assertRaises(ValueError):
            analyze_project(self.root / "nested")

    def test_invalid_manifest_and_limits(self):
        self.write("package.json", "[invalid]")
        self.write("x/inside/other.js")
        self.assertIn("invalid_manifest", self.scan()["issues"])
        for flag, limit in (("MAX_ENTRIES", 1), ("MAX_DEPTH", 0),
                            ("MAX_FILE_BYTES", 2), ("MAX_BYTES", 1)):
            with patch.object(analysis, flag, limit):
                self.assertTrue(self.scan()["truncated"], flag)
        with self.assertRaises(ValueError):
            analyze_project(self.root / "nonexistent")

    def test_invalid_cache_classification_rebuilt_and_sanitized(self):
        self.write("package.json", '{"dependencies":{"vue":"3"}}')
        self.scan()
        cache = next(self.cache.glob("*.json"))
        obj = json.loads(cache.read_text())
        next(iter(obj["entries"].values()))[1] = ["injected command"]
        cache.write_text(json.dumps(obj))
        result = self.scan()
        self.assertEqual(result["cache"]["status"], "rebuilt")
        self.assertEqual(result["frameworks"], ["Vue"])
        self.assertNotIn("injected", cache.read_text())
        self.assertEqual(self.scan()["cache"]["hits"], 1)

    def test_portable_walk_and_command_allowlist(self):
        self.write("web/composer.json", '{"scripts":{"test":"never-run-me"}}')
        self.write("game/pubspec.yaml", "dependencies:\n  flutter:\n    sdk: flutter\n")
        self.write("utils/go.mod", "require github.com/gin-gonic/gin v1")
        self.write("lib/Cargo.toml", "[dependencies]\ntokio = \"1\"")
        self.write("win/demo.csproj")
        self.write("java/pom.xml", "<artifactId>spring-boot</artifactId>")
        with patch.object(analysis, "FD_WALK", False):
            result = analyze_project(self.root)
        self.assertTrue({"Flutter", "Tokio", "Gin", "Spring Boot"} <= set(result["frameworks"]))
        self.assertEqual(set(result["test_commands"]),
                         {"mvn test", "cargo test", "go test ./...", "dotnet test",
                          "composer test", "flutter test"})
        self.assertNotIn("never-run-me", json.dumps(result))
