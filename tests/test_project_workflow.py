from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from planfirst.cli import main


class ProjectFlowTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "project"
        self.root.mkdir()
        self.manifest = self.root / "package.json"
        self.manifest.write_text('{"dependencies":{"react":"1"}}')
        self.state = self.base / "state"
        self.flags = ["--root",str(self.root),"--state-dir",str(self.state),"--json"]

    def cli(self, *args, code=0, flags=True):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = main([*args, *(self.flags if flags else [])])
        self.assertEqual(rc, code, err.getvalue())
        return json.loads(out.getvalue()) if code != 2 else err.getvalue()

    def test_analysis_and_refresh(self):
        report = self.cli("analyze")
        self.assertEqual(report["cache"]["misses"], 1)
        self.assertEqual(self.cli("analyze")["cache"]["hits"], 1)
        result = self.cli("plan","dns")
        self.assertIn("React",result["text"])
        self.assertIn("https://",result["text"])
        self.assertEqual(result["cache"]["hits"], 1)
        self.manifest.write_text('{"dependencies":{"vue":"3"}}')
        new = self.cli("plan","dns","--lang","en")
        self.assertNotIn("React",new["text"])
        self.assertIn("Vue",new["text"])
        self.assertEqual(new["cache"]["misses"], 1)
        self.assertEqual(self.cli("plan","dns","--refresh")["cache"]["hits"],0)
        self.assertEqual(list(self.root.iterdir()),[self.manifest])

    def test_no_cache_without_prior_output(self):
        self.assertFalse(self.cli("analyze","--no-cache")["cache"]["enabled"])
        self.assertFalse(self.cli("plan","disk dolu","--no-cache")["cache"]["enabled"])
        self.assertFalse(self.state.exists())

    def test_block_and_recover(self):
        for index, rc in enumerate([0,3],1):
            with patch('sys.stdin',StringIO("ModuleNotFoundError: demo\n")):
                result = self.cli("guard","unit","--event","fail","--error","-",code=rc)
            self.assertEqual(result["failures"],index)
        self.assertTrue(self.cli("guard","unit",code=3)["blocked"])
        response = self.cli("plan","dns","--action","unit",code=3)
        self.assertNotIn("resolvectl",response["text"])
        self.assertNotIn("cache",response)
        self.assertFalse(self.cli("plan","dns","--action","unit","--evidence","venv fixed")["blocked"])
        self.assertFalse(self.cli("guard","unit","--event","success")["blocked"])
        self.assertFalse(self.cli("plan","dns","--action","unit")["blocked"])

    def test_invalid_inputs(self):
        self.assertIn("Hata",self.cli("plan","dns","--action","unit",flags=False,code=2))
        self.assertIn("Hata",self.cli("guard","step","--event","fail",code=2))
        self.assertIn("Hata",self.cli("guard","step","--event","fail","--error","x",
                                     "--state-dir",str(self.root/"nested"),"--root",str(self.root),
                                     code=2,flags=False))
        self.assertFalse((self.root/"nested").exists())
