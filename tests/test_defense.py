from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from planfirst.defense import review, describe_review

DEMO=Path(__file__).resolve().parents[1]/"examples"/"https-settings.json"
NAME="shop.example.com"


class DefenseTests(TestCase):
    @patch("socket.getaddrinfo",side_effect=AssertionError("network access"))
    @patch("socket.socket",side_effect=AssertionError("network access"))
    def test_local_only(self,*_):
        before=DEMO.read_bytes()
        r=review(NAME.upper(),DEMO)
        self.assertFalse(r["ownership_verified"])
        self.assertEqual([x["status"] for x in r["checks"]],
                         ["nosniff","report_only","max_age_zero","absent"])
        self.assertIn("Yalnızca raporlama",describe_review(r))
        self.assertEqual(DEMO.read_bytes(),before)

    def test_exact_domain(self):
        for host in ["example.com","https://shop.example.com","*.example.com","shop.example.com.evil.test",
                     "shop.example.com:8080","test.shop.example.com","127.0.0.1","",NAME+"\n"]:
            with self.assertRaises(ValueError):
                review(host,DEMO)

    def test_minimal_private_schema(self):
        with TemporaryDirectory() as d:
            f=Path(d)/"input.json"
            for s in ['{"domain":"shop.example.com","https_headers":{"Cookie":"abc"}}',
                      '{"domain":"shop.example.com","https_headers":{"X-content-type-options":"x","X-Content-Type-Options":"nosniff"}}',
                      '{"domain":"shop.example.com","https_headers":[]}',"x"*32769,"[]"]:
                f.write_text(s)
                with self.assertRaises(ValueError):
                    review(NAME,f)
            f.write_text(json.dumps({"domain":NAME,"https_headers":{
                "content-security-policy":"private-string", "REFERRER-POLICY":"unsafe-url",
                "Strict-Transport-Security":"max-age=300; includeSubDomains"}}))
            r=review(NAME,f,"en")
            self.assertNotIn("private-string",str(r))
            self.assertEqual([x["status"] for x in r["checks"]],["absent","present","max_age_positive","review"])
            self.assertIn("Ownership was not verified",describe_review(r,"en"))
