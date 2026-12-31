"""No host packages, man pages or privileged access are required."""
import os
import gzip
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from planfirst import local


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and os.scandir in os.supports_fd, "Linux inventory")
class LocalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.man = self.root / "man"
        self.docs = self.root / "doc"
        self.status = self.root / "dpkg" / "status"
        self.status.parent.mkdir()
        self.docs.mkdir()
        (self.man / "man1").mkdir(parents=True)
        paths = patch.multiple(local, _MAN=self.man, _DOC=self.docs, _STATUS=self.status)
        paths.start()
        self.addCleanup(paths.stop)

    def test_missing_sources(self):
        self.docs.rmdir()
        (self.man / "man1").rmdir()
        self.man.rmdir()
        self.assertEqual(local.local_stats(), {"packages": 0, "man_pages": 0})
        self.assertEqual(local.local_search("linux"), [])

    def test_unique_man_pages_by_section_without_reading_contents(self):
        (self.man / "man5").mkdir()
        for filename in ("man1/demo.1.gz", "man1/demo.1", "man5/demo.5.xz", "man1/a.txt"):
            (self.man / filename).write_bytes(b"invalid compressed content")
        self.assertEqual(local.local_stats()["man_pages"], 2)
        results = local.local_search("Ubuntu demo")
        self.assertEqual({v["name"] for v in results}, {"demo(1)", "demo(5)"})
        self.assertTrue(all(v["kind"] == "man" and v["summary"] == "" for v in results))
        self.assertEqual(local.local_search("demo(5)", 1)[0]["name"], "demo(5)")

    def test_package_metadata_dedup_filters_and_bounds(self):
        (self.docs / "example").mkdir()
        (self.docs / "HTML").mkdir()
        self.status.write_text(
            "Package: example\nStatus: install ok installed\n"
            "Description: SQL database\x1b\u202e" + " table" * 60 + "\n"
            " ignored continuation\n\n"
            "Package: removed\nStatus: deinstall ok config-files\n\n"
            "Package: retained\nStatus: hold ok installed\nDescription: SQL"
        )
        self.assertEqual(local.local_stats(), {"packages": 2, "man_pages": 0})
        item = local.local_search("example")[0]
        self.assertEqual(set(item), {"kind", "name", "summary", "source"})
        self.assertEqual(item["source"], str(self.status))
        self.assertLessEqual(len(item["summary"]), 160)
        self.assertNotIn("\x1b", item["summary"])
        self.assertNotIn("\u202e", item["summary"])
        self.assertEqual(len(local.local_search("sql")), 2)
        self.assertFalse(local.local_search("ignored"))

    def test_never_follow_links_or_open_pipes(self):
        outside = self.root / "other"
        outside.mkdir()
        (outside / "secret.1").touch()
        (self.man / "man1" / "link.1").symlink_to(outside / "secret.1")
        (self.man / "man2").symlink_to(outside)
        (self.docs / "linked").symlink_to(outside)
        self.status.symlink_to(outside / "secret.1")
        self.assertEqual(local.local_stats(), {"packages": 0, "man_pages": 0})
        self.status.unlink()
        os.mkfifo(self.status)
        (self.docs / "linked").unlink()
        self.docs.rmdir()
        self.docs.symlink_to(self.man)
        self.assertEqual(local.local_stats(), {"packages": 0, "man_pages": 0})

    def test_limit_and_exact_match(self):
        for i in range(30):
            (self.docs / f"database-{i}").mkdir()
        (self.docs / "database").mkdir()
        self.assertEqual(local.local_search("database", 1)[0]["name"], "database")
        self.assertEqual(len(local.local_search("database", 1000)), 20)
        self.assertEqual(local.local_search("database", 0), [])
        self.assertEqual(local.local_search("  "), [])
        self.assertEqual(local.local_search(".*"), [])

    def test_fixed_input_budget(self):
        with patch.object(local, "_MAX_ENTRIES", 3):
            for i in range(15):
                (self.docs / f"sample-{i}").mkdir()
            self.assertEqual(local.local_stats()["packages"], 3)

    def test_large_catalogue_returns_only_requested_items(self):
        self.status.write_text("".join(
            f"Package: fixture-{i}\nStatus: install ok installed\nDescription: Sample {i}\n\n"
            for i in range(5000)
        ))
        self.assertEqual(local.local_stats()["packages"], 5000)
        results = local.local_search("fixture-497", limit=3)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0]["name"], "fixture-497")
        self.assertEqual(results[0]["summary"], "Sample 497")

    def test_oversize_status_file_falls_back_to_docs(self):
        self.status.write_text("Package: ignored\nStatus: install ok installed\n")
        (self.docs / "fallback").mkdir()
        with patch.object(local, "_MAX_STATUS", 16):
            self.assertEqual(local.local_stats()["packages"], 1)
            self.assertEqual(local.local_search("fallback")[0]["name"], "fallback")

    def test_manual_plain_keyword_and_limits(self):
        page = self.man / "man1" / "demo.1"
        page.write_text('.TH DEMO 1\n.SH "NAME"\ndemo \\- utility\n' + "example " * 400 +
                        '\n.B \\-\\-flag\nShow \\fBoutput\\fR\n')
        text = local.manual_excerpt("demo")
        self.assertLessEqual(len(text), 1100)
        self.assertIn("demo - utility", text)
        self.assertNotIn("--flag", text)
        hit = local.manual_excerpt("demo", keyword="--FLAG")
        self.assertLessEqual(len(hit), 1100)
        self.assertIn("--flag", hit)
        self.assertIn("Show output", hit)
        self.assertEqual(local.manual_excerpt("demo", keyword=".*"), "")

    def test_manual_gzip_and_no_includes(self):
        (self.man / "man5").mkdir()
        compressed = self.man / "man5" / "app.conf.5.gz"
        compressed.write_bytes(gzip.compress(b'.SH DESCRIPTION\nConfiguration file.\n'))
        self.assertIn("Configuration file.", local.manual_excerpt("app.conf", 5))
        compressed.write_bytes(b"bad")
        self.assertEqual(local.manual_excerpt("app.conf", 5), "")
        page = self.man / "man1" / "stub.1"
        page.write_text(".so man1/target.1\n")
        (self.man / "man1" / "target.1").write_text("hidden")
        self.assertEqual(local.manual_excerpt("stub"), "")

    def test_manual_path_guards_and_budget(self):
        target = self.root / "outside.1"
        target.write_text("outside")
        (self.man / "man1" / "linked.1").symlink_to(target)
        os.mkfifo(self.man / "man1" / "pipe.1")
        (self.man / "man2").symlink_to(self.root)
        (self.root / "outside.2").write_text("outside")
        for name in ("../../outside", "/tmp/file", "", "linked", "pipe", "bad\x00name"):
            self.assertEqual(local.manual_excerpt(name), "")
        for section in (0, 2, 10, True, "../2"):
            self.assertEqual(local.manual_excerpt("outside", section), "")
        encoded = gzip.compress(b"z" * 2_000_000 + b"hidden")
        (self.man / "man1" / "big.1.gz").write_bytes(encoded)
        self.assertEqual(local.manual_excerpt("big", keyword="hidden"), "")
