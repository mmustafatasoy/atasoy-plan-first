from unittest import TestCase
from pathlib import Path
from planfirst.policy import extras,session_fields
from planfirst.defense import review,describe_review

class PolicyTests(TestCase):
    def test_declared(self):
        data=review("shop.example.com",Path(__file__).resolve().parents[1]/'examples/https-expanded.json')
        self.assertFalse(data["ownership_verified"])
        self.assertEqual(len(data["additional"]),9)
        self.assertTrue(all(c["status"]=="observed" for c in data["additional"]))
        self.assertIn("HttpOnly",describe_review(data))
        self.assertNotIn("geolocation=()",str(data))

    def test_negative(self):
        rows=extras({"content-security-policy":"default-src 'self'; script-src *",
                     "cache-control":"public, private"},{"same_site":"None","secure":False},"en")
        vals={r["header"]:r["status"] for r in rows}
        for label in ["Framing","CSP script sources","CSP object-src","Cache-Control","Session Secure","Session SameSite"]:
            self.assertEqual(vals[label],"review")
        self.assertEqual(vals["Session HttpOnly"],"unknown")
        self.assertTrue(all(c["status"]=="unknown" for c in extras({},{},"tr")))

    def test_secret_exclusion(self):
        for attrs in ([],{"id":"xxx"},{"value":"xxx"},{"secure":"yes"},{"same_site":"foo"},{"http_only":1}):
            with self.assertRaises(ValueError):
                session_fields(attrs)
