from unittest import TestCase
from planfirst.routing import choose_model


class RoutingTests(TestCase):
    def setUp(self):
        self.catalog = [
            {"id":"small", "tasks":["lookup","code"], "local":True,"context":2048,
             "input_per_million":0,"output_per_million":0},
            {"id":"large", "tasks":["lookup","code","diagnose","design"], "local":False,
             "context":32768,"input_per_million":1.2,"output_per_million":2.4}]

    def test_cost_and_budget(self):
        r=choose_model("Hatayı bul",self.catalog,input_tokens=1000,output_tokens=500)
        self.assertEqual(r["model"],"large")
        self.assertEqual(r["cost"],"0.0024")
        self.assertIsNone(choose_model("Hatayı bul",self.catalog,local_only=True)["model"])
        self.assertIsNone(choose_model("Hatayı bul",self.catalog,budget="0")["model"])
        self.assertIsNone(choose_model("Hatayı bul",self.catalog,input_tokens=50000)["model"])
        self.assertEqual(choose_model("write a function",self.catalog)["model"],"small")

    def test_context_and_validation(self):
        self.assertEqual(choose_model("HTML tasarım",self.catalog)["task"],"design")
        self.assertEqual(choose_model("explain",self.catalog,input_tokens=2040)["model"],"large")
        for cat in [[],self.catalog*2, [dict(self.catalog[0],local="true")],
                    [dict(self.catalog[0],context=True)], [dict(self.catalog[0],input_per_million="NaN")]]:
            with self.assertRaises(ValueError):
                choose_model("a",cat)
        with self.assertRaises(ValueError):
            choose_model("a",self.catalog,budget=-1)

    def test_signal_routing(self):
        from planfirst.diagnosis import PATTERNS
        cases = ["ENOSPC","ModuleNotFoundError","EADDRINUSE","Unable to acquire the dpkg frontend lock",
                 "Gradle requires Java","INSTALL_FAILED_OLDER_SDK","INSTALL_FAILED_VERSION_DOWNGRADE",
                 "EBADENGINE","OOMKilled","EROFS","EACCES","SERVFAIL","TabError: bad indentation",
                 "SQLITE_CORRUPT","exec format error"]
        self.assertEqual(len(cases),len(PATTERNS))
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(choose_model(text,self.catalog)["task"],"diagnose")
                self.assertIsNone(choose_model(text,self.catalog,local_only=True)["model"])
