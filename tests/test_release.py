import io
import json
import tempfile
from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from unittest import TestCase
from unittest.mock import patch

from planfirst.cli import main

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"


class IntegrationTests(TestCase):
    def invoke(self,*args,status=0):
        out,err = io.StringIO(),io.StringIO()
        with redirect_stderr(err),redirect_stdout(out):
            rc=main([str(x) for x in args]+["--json"])
        self.assertEqual(rc,status,err.getvalue())
        if status==2:
            self.assertFalse(out.getvalue())
            return err.getvalue()
        return json.loads(out.getvalue())

    def test_diagnose_stdin_and_validation(self):
        with patch("sys.stdin",io.StringIO("line one\nENOSPC secret-x")):
            r=self.invoke("diagnose","-","--facts",'{"bytes_free":10,"inodes_free":0}')
        self.assertEqual(r["primary"]["id"],"inodes")
        self.assertNotIn("secret-x",str(r))
        self.assertEqual(r["primary"]["line"],2)
        for invalid in ("null","[]","bad json",'{"inodes_free":"5"}'):
            self.assertIn("Hata",self.invoke("diagnose","ENOSPC","--facts",invalid,status=2))
        self.assertIn("Olası neden",self.invoke("plan","ENOSPC"))

    def test_route_and_optional_recall(self):
        with tempfile.TemporaryDirectory() as d:
            project=Path(d)/"repo"
            project.mkdir()
            flags=["--root",project,"--state-dir",Path(d)/"private"]
            catalog=["--models",EXAMPLES/"models.json"]
            item=self.invoke("memory","add","--note","DNS staging fixture",*flags)
            self.assertEqual(self.invoke("memory","list","--query","dns",*flags),[item])
            self.assertNotIn("staging",self.invoke("plan","DNS",*flags)["text"])
            enabled=self.invoke("plan","DNS","--memory",*catalog,*flags)
            self.assertIn("staging",enabled["text"])
            self.assertEqual(enabled["route"]["model"],"example-local")
            self.assertEqual(self.invoke("memory","remove","--id",item["id"],*flags),{"removed":True})
            self.assertEqual(self.invoke("memory","list",*flags),[])
            self.assertIsNone(self.invoke("route","Android hata","--local-only",*catalog)["model"])
            self.assertIn("--root",self.invoke("plan","dns","--memory",status=2))
            self.assertIn("--models",self.invoke("plan","dns","--local-only",status=2))

    def test_guard_precedes_memory_and_recommendation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo"
            root.mkdir()
            flags=["--root",root,"--state-dir",Path(d)/"private"]
            self.invoke("memory","add","--note","dns private marker",*flags)
            for code in (0,3):
                self.invoke("guard","case","--event","fail","--error","one",*flags,status=code)
            obj=self.invoke("plan","dns","--action","case","--memory","--models",EXAMPLES/"models.json",
                            *flags,status=3)
            self.assertNotIn("private marker",str(obj))
            self.assertNotIn("route",obj)

    def test_report(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"report.html"
            flags=["usage","--csv",EXAMPLES/"usage-demo.csv","--html",target]
            self.assertEqual(sum(group["pairs"] for group in self.invoke(*flags)),8)
            self.assertIn("sample=true",target.read_text())
            self.invoke(*flags,status=2)
