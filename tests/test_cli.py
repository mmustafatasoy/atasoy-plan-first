from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import json
import tempfile
import unittest
from planfirst.cli import main

class CliTests(unittest.TestCase):
    def invoke(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = main(list(args))
        return status, out.getvalue(), err.getvalue()

    def test_english_and_json(self):
        rc, out, _ = self.invoke("plan", "No space left on device", "--lang", "en", "--json")
        self.assertEqual(rc, 0)
        self.assertIn("Verification", json.loads(out))
        rc, out, _ = self.invoke("topics", "--json")
        self.assertEqual(rc, 0)
        self.assertTrue({"linux","development"}.issubset({i["pack"] for i in json.loads(out)}))

    def test_invalid_source_root(self):
        with tempfile.TemporaryDirectory() as root:
            rc, out, err = self.invoke("context", "symbol", "--root", str(Path(root)/'missing'))
            self.assertEqual(rc, 2)
            self.assertFalse(out)
            self.assertIn("Hata", err)

    def test_doc_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'runbook.md').write_text('Evidence for the timer issue.')
            db = str(root/'test.db')
            rc, _, _ = self.invoke('index', '--root', temp, '--db', db)
            self.assertEqual(rc,0)
            rc, out, _ = self.invoke('docs', 'timer', '--db', db)
            self.assertIn('runbook.md',out)
            self.assertEqual(rc,0)
            self.assertEqual(self.invoke('index','--root',temp,'--db',db)[0],2)
