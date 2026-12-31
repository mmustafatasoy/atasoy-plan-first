import unittest
from unittest.mock import patch
from planfirst.manuals import lookup

class LookupTests(unittest.TestCase):
    def test_reject_bad_queries(self):
        for args in [('../x',1), ('name',11),('df',1,'','custom'), ('a/pos',2)]:
            with self.assertRaises(ValueError):
                lookup(*args)

    @patch('planfirst.manuals.manual_excerpt',return_value='manual text')
    def test_options(self, excerpt):
        self.assertNotIn("https:",lookup("df"))
        for series,slug in [('22.04','jammy'),('24.04','noble'),('26.04','resolute')]:
            result=lookup('df',1,'inodes',series)
            self.assertIn("manual text",result)
            self.assertIn(f"/{slug}/man1/df.1.html",result)
            excerpt.assert_called_with('df',1,'inodes')
