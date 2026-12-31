import csv
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from planfirst.cli import main
from planfirst.context import search_context
from planfirst.language import fold, variants
from planfirst.plans import match
from planfirst.templates import create, templates, TEMPLATES
from planfirst.usage import HEADER
from tools.benchmark import CASES, DIGEST, prompts, correct
from tools.evaluate_search import score
from tools.release_pages import token_page

ROOT = Path(__file__).resolve().parents[1]


class StarterTests(TestCase):
    def test_starter_files_and_overwrite(self):
        with TemporaryDirectory() as tmp:
            self.assertEqual([t["id"] for t in templates()], ["studio", "orchard", "godot"])
            for key in TEMPLATES:
                output = Path(tmp).resolve() / key
                result = create(key, output)
                self.assertEqual(set(f.name for f in output.iterdir()), set(TEMPLATES[key][0]))
                entry = Path(result["entry"])
                self.assertGreater(entry.stat().st_size, 0)
                entry.write_text("user edits")
                with self.assertRaises(FileExistsError):
                    create(key, output)
                self.assertEqual(entry.read_text(), "user edits")

    def test_invalid_starter_or_parent(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with self.assertRaises(ValueError):
                create("../", root / "x")
            with self.assertRaises(ValueError):
                create("studio", root / "missing" / "x")
            self.assertEqual(list(root.iterdir()), [])
            try:
                (root / "alias").symlink_to(root, target_is_directory=True)
            except OSError:
                self.skipTest("No symlinks on this platform")
            with self.assertRaises(ValueError):
                create("orchard", root / "alias" / "x")
            self.assertFalse((root / "x").exists())

    def test_cleanup_if_copy_fails(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp).resolve() / "orbit"
            with patch("planfirst.templates.shutil.copyfileobj", side_effect=OSError):
                with self.assertRaises(OSError):
                    create("godot", output)
            self.assertFalse(output.exists())


class ReleaseTests(TestCase):
    def test_focused_lines(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sample.py").write_text("previous = 1\nLIMIT = 5\nfollowing = 3\n")
            self.assertIn("previous", search_context(root, "LIMIT =")["text"])
            self.assertEqual(search_context(root, "LIMIT =", focus=True)["text"],
                             "sample.py:2: LIMIT = 5")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["context", "LIMIT =", "--focus", "--root", tmp, "--json"]), 0)
            self.assertEqual(json.loads(stdout.getvalue())["text"], "sample.py:2: LIMIT = 5")

    def test_turkish_variants(self):
        self.assertEqual(variants(fold("Doker Phyton Gradel")), "docker python gradle")
        self.assertEqual(variants(fold("SÜRÜMÜNÜ AĞ BAĞLANTISI DİZİNLERDE")), "surum ag baglanti dizin")
        self.assertEqual(variants(fold("ENOSPC 503")), "enospc 503")

    def test_turkish_report(self):
        rows = json.loads((ROOT / "benchmarks/search-tr.json").read_text("utf-8"))
        self.assertEqual(len({r["query"] for r in rows}), 50)
        self.assertEqual(score(rows, "release_040"), (26, 27, 16))
        self.assertEqual(score(rows, "release_050"), (27, 34, 9))
        for row in rows:
            self.assertEqual([g["id"] for g in match(row["query"], 3)], row["release_050"])

    def test_traces_and_measured_input_hashes(self):
        for name, total, wins in [("focus", 2919, 9), ("neighbor", 3309, 8)]:
            folder = ROOT / "benchmarks" / name
            data = json.loads((folder / "traces.json").read_text("utf-8"))
            self.assertEqual(data["sha256"], DIGEST)
            self.assertEqual(data["focus"], name == "focus")
            with (folder / "usage.csv").open(encoding="utf-8", newline="") as stream:
                entries = list(csv.DictReader(stream))
            runs = data["runs"]
            self.assertEqual(len(entries), len(runs))
            self.assertEqual(len(runs), 2 * len(CASES))
            for entry, run in zip(entries, runs):
                self.assertEqual(entry, {k: str(run[k]) for k in HEADER})
                case = CASES[run["run"] - 1]
                prompt = prompts(case, focus=data["focus"])[run["mode"]]
                self.assertEqual(run["input_sha256"], sha256(prompt.encode()).hexdigest())
                self.assertEqual(correct(run["answer"], case[4]), run["success"])
                usage = run["usage"]
                self.assertEqual(run["total_tokens"], usage["prompt_tokens"] + usage["completion_tokens"])
            for mode, expected, right in [("baseline", 14392, 9), ("planfirst", total, wins)]:
                items = [r for r in runs if r["mode"] == mode]
                self.assertEqual({r["run"] for r in items}, set(range(1, 13)))
                self.assertEqual(sum(r["total_tokens"] for r in items), expected)
                self.assertEqual(sum(r["success"] for r in items), right)

    def test_generated_report(self):
        self.assertEqual(token_page(), (ROOT / "token-report.html").read_text("utf-8"))
        page = (ROOT / "docs/index.html").read_text("utf-8")
        self.assertNotIn("__PAGES__", page)
        self.assertIn("79.72%", page)
