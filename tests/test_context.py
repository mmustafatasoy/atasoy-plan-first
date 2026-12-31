import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from planfirst import context


class ContextTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.root.mkdir()

    def store(self, path, source):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(source if isinstance(source, bytes) else source.encode())
        return file

    def search(self, query="needle", **kw):
        return context.search_context(self.root, query, **kw)

    def test_case_insensitive_literal_with_context_and_relative_path(self):
        source = "outside\nbefore\nNEEDLE[.]\nafter\nneedleX\n"
        self.store("src/main.py", source)
        result = self.search("needle[.]")
        self.assertEqual(result["files_scanned"], 1)
        self.assertEqual(result["chars_scanned"], len(source))
        self.assertFalse(result["truncated"])
        self.assertEqual(result["text"].splitlines(), [
            "src/main.py:2: before",
            "src/main.py:3: NEEDLE[.]",
            "src/main.py:4: after",
        ])
        self.assertEqual(self.search("outside.*")["text"], "")

    def test_overlap_no_duplicate_and_safe_controls(self):
        self.store("a.rs", "needle1\n\x1b[32mneedle2\u202e\nlast")
        text = self.search()["text"]
        self.assertEqual(text.count("a.rs:2:"), 1)
        self.assertNotIn("\x1b", text)
        self.assertNotIn("\u202e", text)

    def test_skip_non_source_private_and_generated(self):
        for file in (".env", ".git/h.py", "secrets.json", "credentials.yml",
                     "private_key.py", "settings.pem", "src/.local.js",
                     "node_modules/x.js", "vendor/y.c", "dist/a.js",
                     "x.min.js", "build/b.kt", "cache.bin", "v/secret/config.py"):
            self.store(file, "needle")
        self.store("binary.c", b"needle\x00text")
        self.store("encoded.cpp", b"needle\xff")
        self.store("keys.kt", "-----BEGIN OPENSSH PRIVATE KEY-----\nneedle")
        self.assertEqual(self.search()["text"], "")

    def test_nearby_secrets_are_not_shown_or_searchable(self):
        self.store("app.py", 'password = "super-private"\nneedle\n'
                   'Authorization: Bearer abcdef12345\nneedle\n'
                   'url = "https://guest:super-private@localhost"\nneedle\n'
                   '"apiKey": "super-private"\nneedle\n'
                   'API_TOKEN="super-private"\nneedle\n'
                   'value = "ghp_' + "A" * 36 + '"')
        text = self.search()["text"]
        self.assertIn("needle", text)
        for secret in ("super-private", "abcdef12345", "ghp_"):
            self.assertNotIn(secret, text)
            self.assertEqual(self.search(secret)["text"], "")

    def test_symlink_files_dirs_and_root(self):
        outside = self.root.parent / "outside"
        outside.mkdir()
        (outside / "other.py").write_text("needle")
        try:
            (self.root / "file.py").symlink_to(outside / "other.py")
            (self.root / "link").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assertEqual(self.search()["text"], "")
        with self.assertRaises(ValueError):
            context.search_context(self.root / "link", "needle")

    def test_ignore_large_and_unreadable_and_special(self):
        self.store("huge.py", "needle" + " " * context.MAX_FILE_BYTES)
        self.store("a.py", "needle")
        if hasattr(os, "mkfifo"):
            os.mkfifo(self.root / "pipe.py")
        result = self.search()
        self.assertEqual(result["files_scanned"], 1)
        self.assertEqual(result["text"], "a.py:1: needle")
        self.assertTrue(result["truncated"])
        with patch("planfirst.context.os.open", side_effect=PermissionError):
            self.assertEqual(self.search()["text"], "")

    def test_small_output_and_large_matching_line(self):
        self.store("x.py", "x" * 8000 + "needle" + "d" * 3000)
        for limit in [1, 40, 512]:
            result = self.search(max_chars=limit)
            self.assertLessEqual(len(result["text"]), limit)
            if limit > 20:
                self.assertIn("needle", result["text"])
            self.assertTrue(result["truncated"])

    def test_limit_total_and_entry_count(self):
        for i in range(4):
            self.store(f"{i}.rs", "needle\n")
        for param, limit in (("MAX_FILES", 1), ("MAX_ENTRIES", 1), ("MAX_BYTES", 7)):
            with patch.object(context, param, limit):
                result = self.search()
                self.assertEqual(result["files_scanned"], 1)
                self.assertTrue(result["truncated"])
        result = self.search(max_chars=20)
        self.assertTrue(result["truncated"])
        self.assertLessEqual(len(result["text"]), 20)

    def test_invalid_files_still_use_attempt_budget(self):
        self.store("a.py", b"\x00")
        self.store("b.py", "needle")
        with patch.object(context, "MAX_FILES", 1):
            result = self.search()
        self.assertEqual(result["text"], "")
        self.assertTrue(result["truncated"])

    def test_portable_walk_and_depth_limit(self):
        self.store("src/more/main.kt", "needle")
        with patch.object(context, "FD_WALK", False):
            self.assertIn("src/more/main.kt:1:", self.search()["text"])
            with patch.object(context, "MAX_DEPTH", 1):
                result = self.search()
        self.assertTrue(result["truncated"])
        self.assertEqual(result["text"], "")

    def test_validation(self):
        for query in (" ", "a\nb", "x" * 257):
            with self.assertRaises(ValueError):
                self.search(query)
        with self.assertRaises(ValueError):
            self.search(max_chars=0)
        with self.assertRaises(ValueError):
            context.search_context(self.root / "missing", "q")
