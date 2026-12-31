from pathlib import Path
import tempfile
import unittest

from planfirst.docs import build_index, search_docs

class DocsTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.root=self.base/'docs'
        self.root.mkdir()
        self.db=self.base/'help.db'

    def test_search(self):
        (self.root/'Guide.md').write_text('Çözüm KILAVUZU\n'+'\n'.join(f'uzun satır {i}' for i in range(800))+'\nArama örneği systemd-journald',encoding='utf-8')
        (self.root/'.secret.md').write_text('arama')
        (self.root/'test.txt').write_text('random')
        (self.root/'ignored.txt').symlink_to(self.root/'test.txt')
        self.assertEqual(build_index(self.root,self.db)['files'],2)
        hits=search_docs(self.db,'systemd-journald')
        self.assertEqual(hits[0]['path'],'Guide.md')
        self.assertIn('örneği',hits[0]['text'])
        self.assertTrue(search_docs(self.db,'cozum'))
        self.assertFalse(search_docs(self.db,'missing AND !*'))
        with self.assertRaises(FileExistsError):
            build_index(self.root,self.db)

    def test_empty_and_bad(self):
        with self.assertRaises(ValueError):
            build_index(self.root,self.db)
        self.assertFalse(self.db.exists())
        with self.assertRaises((FileNotFoundError,ValueError)):
            search_docs(self.db,'test')
        self.assertFalse(self.db.exists())
