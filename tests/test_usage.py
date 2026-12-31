from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from planfirst.usage import summarize, dashboard

HEADER = "model,task,run,mode,total_tokens,success\n"


class UsageTests(TestCase):
    def test_no_cherry_picking(self):
        group=summarize(StringIO(HEADER+
            "m,t,1,baseline,100,1\nm,t,1,planfirst,50,0\n"
            "m,t,2,planfirst,60,1\nm,t,2,baseline,80,1\n"))[0]
        self.assertEqual(group["baseline"]["median"],90)
        self.assertEqual(group["planfirst"]["per_success"],110)
        self.assertEqual(group["regressions"],1)
        self.assertEqual(group["planfirst"]["wins"],1)
        self.assertEqual(group["pairs"],2)
        self.assertAlmostEqual(group["median_saving_pct"],38.89)

    def test_panel_rounding(self):
        for n,expected in [(31,3.13),(33,-3.13)]:
            row=summarize(StringIO(HEADER+
                f"m,t,1,baseline,32,1\nm,t,1,planfirst,{n},1\n"))[0]
            self.assertEqual(row["median_saving_pct"],expected)

    def test_reject_invalid(self):
        for rows in ["","m,t,a,baseline,100,1\n","m,t,a,baseline,0,1\n",
                     "m,t,a,baseline,10,1\nm,t,a,baseline,10,1\n"]:
            with self.assertRaises(ValueError):
                summarize(StringIO(HEADER+rows))

    def test_safe_embedding_no_overwrite(self):
        with TemporaryDirectory() as temp:
            path=Path(temp) / "report.html"
            sample=summarize(StringIO(HEADER+
                "m,</script>,1,baseline,10,0\nm,</script>,1,planfirst,11,0\n"))
            self.assertIsNone(sample[0]['baseline']['per_success'])
            dashboard(path,sample)
            text=path.read_text()
            self.assertEqual(text.count("</script>"),1)
            self.assertNotIn("__GROUPS__",text)
            with self.assertRaises(FileExistsError):
                dashboard(path,sample)
