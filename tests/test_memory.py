from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from planfirst.memory import memory


class NotesTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'demo'
        self.root.mkdir()
        self.state = self.base / 'state'

    def act(self, event="list", **kwargs):
        return memory(self.root, self.state, event, **kwargs)

    def test_persist_filter_and_revoke(self):
        self.assertEqual(self.act(), [])
        self.assertFalse(self.state.exists())
        note = self.act("add", kind="decision", note="Gradle için JDK 17 seçildi.")
        self.assertEqual(self.act("add", kind="decision", note=note["note"])["id"],note["id"])
        self.act("add",kind="test",note="Menü testi geçti.")
        self.assertEqual(len(self.act()),2)
        self.assertEqual(self.act(query="gradle"),[note])
        self.assertEqual(len(self.act(query="MENU")),1)
        self.assertEqual(self.act(query="olmayan"),[])
        self.assertTrue(self.act("remove",entry_id=note["id"])["removed"])
        self.assertFalse(self.act("remove",entry_id=note["id"])["removed"])
        self.assertEqual(self.act(query="JDK"),[])

    def test_paths_and_scope(self):
        self.act("add",note="Scene validation needed")
        other = self.base/'other'
        other.mkdir()
        self.assertEqual(memory(other,self.state),[])
        self.assertFalse(list(self.root.iterdir()))
        with self.assertRaises(ValueError):
            memory(self.root,self.root/'log','add',note="invalid")
        link = self.base/'state_link'
        link.symlink_to(self.state,target_is_directory=True)
        with self.assertRaises(ValueError):
            memory(self.root,link,'add',note="invalid")

    def test_secret_rejection(self):
        for text in ["  ","foo\nbar","x"*401,"api_key=abc123","password: test",
                     "Authorization: Bearer abcdefg","Gizli şifre = abc","-----BEGIN PRIVATE KEY-----"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.act("add", note=text)
        self.assertFalse(self.state.exists())
