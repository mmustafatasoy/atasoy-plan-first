import unittest
from collections import Counter
from pathlib import Path
import json
from planfirst.plans import guides, match, plan, fold

PACK_COUNTS = {
    "linux": 60,
    "development": 40,
    "operations": 65,
    "engineering": 70,
    "studio": 65,
    "sysadmin": 240,
    "devlab": 240,
    "creator": 220,
}


class PlanTests(unittest.TestCase):
    def test_data(self):
        data = guides()
        self.assertEqual(len(data), 1000)
        self.assertEqual(Counter(g["pack"] for g in data), PACK_COUNTS)
        self.assertEqual(len({g['id'] for g in data}),len(data))
        for g in data:
            with self.subTest(id=g["id"]):
                self.assertTrue(g['url'].startswith('https://'))
                self.assertTrue(g['commands'] and g['terms'])
                self.assertNotRegex(' '.join(g['commands']),r'\bsudo\b|[;><`]|\b(rm|chmod|reboot|kill)\b')
                for lang in ['tr','en']:
                    for key in ['title','check','verify']:
                        self.assertTrue(g[f'{key}_{lang}'].strip())
                    self.assertEqual(g['id'],match(g[f'title_{lang}'])[0]['id'])
                    self.assertIn(g['url'],plan(g['id'],lang))
    def test_unmatched(self):
        self.assertEqual(match('ubuntu linux'),[])
        self.assertEqual(match('xyzxyzabc'),[])
        self.assertNotIn('https://',plan('xyzxyzabc'))
        self.assertNotIn('sk_secret',plan('xyzxyzabc sk_secret'))
        with self.assertRaises(ValueError):
            match(' ')
    def test_tr_and_en(self):
        for prompt,expected in [('Ubuntu DNS çalışmıyor','dns'),('ubuntu apt kilitli','apt'),('NO SPACE LEFT ON DEVICE','df'),('dns resolution failed','dns')]:
            with self.subTest(prompt=prompt):
                self.assertIn(expected, plan(prompt).lower())

    def test_canonical_queries(self):
        for g in guides():
            for query in g["terms"]:
                with self.subTest(query=query):
                    self.assertEqual(match(query)[0]["id"],g["id"])

    def test_discover(self):
        self.assertIn('gradle-jdk',plan('Gradle'))
        self.assertIn('python-import',plan('python','en'))
        self.assertNotIn('https://',plan('Linux ağ çalışmıyor'))

    def test_catalog_examples(self):
        canonical = {
            fold(phrase)
            for guide in guides()
            for phrase in (guide["id"], guide["title_tr"], guide["title_en"], *guide["terms"])
        }
        seen = set()
        for pack, expected in PACK_COUNTS.items():
            entries = {g["id"]:g for g in guides() if g["pack"]==pack}
            self.assertEqual(len(entries), expected)
            samples = Path(__file__).with_name(pack + "_examples.json")
            examples = json.loads(samples.read_text(encoding="utf-8"))
            self.assertEqual(set(entries),set(examples))
            for item,query in examples.items():
                with self.subTest(pack=pack, item=item):
                    normalized = fold(query)
                    self.assertTrue(normalized)
                    self.assertNotIn(normalized, canonical)
                    self.assertNotIn(normalized, seen)
                    seen.add(normalized)
                    results = match(query, limit=1)
                    self.assertTrue(results, query)
                    self.assertEqual(results[0]["id"], item)
        self.assertEqual(len(seen), len(guides()))

    def test_unique_guides(self):
        for column in ["id","title_tr","title_en","check_tr","check_en","verify_tr","verify_en"]:
            with self.subTest(column=column):
                counts = Counter(fold(g[column]) for g in guides())
                self.assertEqual([text for text, n in counts.items() if n > 1], [])
                self.assertEqual(len(counts), len(guides()))

    def test_normalization(self):
        self.assertEqual(fold("İkinci EKRAN"), "ikinci ekran")
        self.assertEqual(fold("çalışmıyor ıŞıK"), "calismiyor isik")
        self.assertEqual(match("UbUnTu APT KİLİTLİ")[0]["id"], "apt-lock")

    def test_compound_questions(self):
        questions=json.loads(Path(__file__).with_name("search_regressions.json").read_text())
        for case in questions:
            expected, query = case['id'],case['query']
            with self.subTest(expected=expected):
                self.assertEqual([g["id"] for g in match(query)], [expected])

    def test_special_error_context(self):
        from planfirst.diagnosis import diagnose
        for query,expected in [("exec format error","cpu-architecture"),
                               ("docker exec format error","docker-arch"),
                               ("gradlew permission denied","ci-executable"),
                               ("ci permission denied","ci-executable"),
                               ("executable permission denied","noexec-mount"),
                               ("adb permission denied","android-usb")]:
            with self.subTest(query=query):
                self.assertEqual(diagnose(query)["primary"]["id"],expected)
