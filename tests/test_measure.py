import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stdout, redirect_stderr

from tools.measure import main, report


HEADER = "model,task,run,mode,total_tokens,success\n"


def compare(rows):
    return report(io.StringIO(HEADER + rows))


class MeasureTests(unittest.TestCase):
    def test_unordered_trials_ratios_of_medians(self):
        text = compare("m,t,b,baseline,200,0\nm,t,c,planfirst,500,1\n"
                       "m,t,b,planfirst,150,1\nm,t,a,baseline,100,1\n"
                       "m,t,c,baseline,10000,1\nm,t,a,planfirst,140,1\n")
        self.assertIn("200 → 150", text)
        self.assertIn("25.00%", text)
        self.assertIn("2/3 → 3/3", text)
        self.assertNotIn("UYARI", text)

    def test_even_median_increase_and_paired_quality_warning(self):
        text = compare("m,t,1,baseline,10,1\nm,t,1,planfirst,11,0\n"
                       "m,t,2,baseline,11,0\nm,t,2,planfirst,12,1\n")
        self.assertIn("10.5 → 11.5", text)
        self.assertIn("-9.52%", text)
        self.assertIn("UYARI", text)
        self.assertIn("1/2 → 1/2", text)
        self.assertIn("gerileme", text)

    def test_invalid_or_unpaired_rejected(self):
        base = "m,t,1,baseline,90,1\n"
        other = "m,t,1,planfirst,70,0\n"
        for rows in ["", base, base * 2 + other, other + base + other,
                     base + "x,t,1,planfirst,70,0", base + "m,u,1,planfirst,70,1",
                     base + "m,t,2,planfirst,70,0", base + "m,t,1,bad,70,0",
                     base + "m,t,1,planfirst,0,0", base + "m,t,1,planfirst,20.0,0",
                     base + "m,t,1,planfirst,70,2", base + ",t,1,planfirst,70,0",
                     base + other.strip() + ",extra", base + "m,t,1,planfirst,70"]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                compare(rows)
        with self.assertRaises(ValueError):
            report(io.StringIO("bad,header\n" + base + other))

    def test_cli_does_not_pool_models_or_tasks(self):
        rows = HEADER
        for model, task in (("a", "x"), ("a", "y"), ("b", "x")):
            rows += f"{model},{task},1,baseline,90,1\n{model},{task},1,planfirst,60,1\n"
        with TemporaryDirectory() as d:
            path = Path(d) / "results.csv"
            path.write_text(rows, encoding="utf-8-sig")
            with redirect_stdout(io.StringIO()) as out:
                main([str(path)])
            self.assertEqual(out.getvalue().count("33.33%"), 3)
            path.write_text(rows + "m,t,1,baseline,90,1\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as err:
                    main([str(path)])
            self.assertEqual(err.exception.code, 2)
            self.assertEqual(out.getvalue(), "")
