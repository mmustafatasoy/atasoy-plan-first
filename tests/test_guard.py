import concurrent.futures
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from planfirst.guard import retry_guard, RETENTION


class GuardTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.state = self.base / "state"
        self.root = self.base / "repo"
        self.root.mkdir()

    def guard(self, event="check", error="", action="run tests", root=None, evidence=""):
        return retry_guard(root or self.root, self.state, action, event, error, evidence)

    def test_twice_then_stop(self):
        self.assertFalse(self.guard()["blocked"])
        self.assertEqual(self.guard("fail", "failed")["failures"], 1)
        self.assertEqual(self.guard("check")["failures"], 1)
        self.assertTrue(self.guard("fail", "failed")["blocked"])
        self.assertTrue(self.guard()["blocked"])
        self.assertFalse(self.guard("success")["blocked"])
        self.assertEqual(self.guard()["failures"], 0)

    def test_ignore_noise_keep_meaning(self):
        self.guard("fail", "2026-01-01T00:00:00Z \x1b[31mEACCES\x1b[0m  pid=921")
        self.assertTrue(self.guard("fail", "2026-01-01T00:00:21Z EACCES pid=111")["blocked"])
        self.guard("success")
        self.guard("fail", "HTTP 403")
        self.assertFalse(self.guard("fail", "HTTP 404")["blocked"])

    def test_distinct_approach_or_changed_input(self):
        other = self.base / "other"
        other.mkdir()
        for _ in range(2):
            self.guard("fail", "network")
        self.assertFalse(self.guard(root=other)["blocked"])
        self.assertFalse(self.guard(action="run   different  tests")["blocked"])
        self.assertFalse(self.guard(evidence="settings revised")["blocked"])
        self.assertTrue(self.guard(action="  run tests  ")["blocked"])

    def test_no_plaintext(self):
        self.guard("fail","private ERROR ABCD", "SECRET_COMMAND", evidence="private EMAIL")
        state = b"".join(p.read_bytes() for p in self.state.rglob("*") if p.is_file())
        self.assertTrue(state)
        for value in [b"private ERROR", b"SECRET_COMMAND", b"private EMAIL", str(self.root).encode()]:
            self.assertNotIn(value, state)

    def test_invalid(self):
        for values in [dict(action=""),dict(event="fail"),dict(event="destructive"),
                       dict(error="ignored"),dict(root=self.base/"missing"),
                       dict(action="a"*513),dict(error="x"*9000,event="fail")]:
            with self.assertRaises(ValueError):
                self.guard(**values)
        linked = self.base/"linked"
        linked.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.guard(root=linked)

    def test_expiry(self):
        with patch("planfirst.guard.time.time", return_value=110):
            self.guard("fail","a")
            self.assertTrue(self.guard("fail","a")["blocked"])
        with patch("planfirst.guard.time.time", return_value=111+RETENTION):
            self.assertEqual(self.guard()["failures"],0)

    def test_simultaneous(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda i:self.guard("fail","same"),range(4)))
        self.assertTrue(self.guard()["blocked"])
        self.assertEqual(sum(not answer["blocked"] for answer in results),1)

    def test_unsafe_state_directory_refused(self):
        self.state.mkdir()
        (self.state/"retries").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.guard("fail","network")
        self.assertEqual(list(self.root.iterdir()),[])

    def test_history_bounded_and_repeated_checks_do_not_extend_block(self):
        with patch("planfirst.guard.MAX_ROWS",2):
            for action in ["a","b","c"]:
                self.guard("fail","oops",action=action)
            self.assertEqual(self.guard(action="a")["failures"],0)
            self.assertEqual(self.guard(action="c")["failures"],1)
        with patch("planfirst.guard.time.time",return_value=101):
            self.guard("fail","oops",action="timed")
            self.guard("fail","oops",action="timed")
        with patch("planfirst.guard.time.time",return_value=101+RETENTION-1):
            self.assertTrue(self.guard(action="timed")["blocked"])
        with patch("planfirst.guard.time.time",return_value=101+RETENTION):
            self.assertFalse(self.guard(action="timed")["blocked"])
