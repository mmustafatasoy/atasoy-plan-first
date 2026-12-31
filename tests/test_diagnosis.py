import unittest
from planfirst.diagnosis import diagnose


class DiagnosisTests(unittest.TestCase):
    def test_no_echo_and_trace(self):
        d=diagnose("log secrets xxxxxxxxxxx\nModuleNotFoundError: privateName\nbuild failed",
                   {"same_environment":False}, "en")
        self.assertEqual(d['primary']['id'],"python-import")
        self.assertEqual(d['primary']['line'],2)
        self.assertEqual(d['primary']['status'],"supported")
        self.assertNotIn("privateName",str(d))
        self.assertNotIn("xxxxxxxxxxx",str(d))
        self.assertIn("https://",d['primary']['source'])

    def test_exhaustion(self):
        self.assertEqual(diagnose("ENOSPC")['primary']['status'],'hypothesis')
        a=diagnose("ENOSPC",{"bytes_free":4096, "inodes_free":0})
        self.assertEqual(a['primary']['id'],'inodes')
        self.assertEqual(a['primary']['status'],'supported')
        b=diagnose("no space left on device",{"bytes_free":1024,"inodes_free":55})
        self.assertEqual(b['primary']['status'],'conflict')

    def test_competing_errors(self):
        r=diagnose("ENOSPC\nModuleNotFoundError\nENOSPC",{"module_visible":False})
        self.assertEqual(r['primary']['id'],"python-import")
        self.assertEqual(r['others'][0]['id'],'disk-space')
        self.assertEqual(len(r['others']),1)
        self.assertEqual(diagnose("INSTALL_FAILED_OLDER_SDK",{"device_api":32,"min_sdk":34})["primary"]["status"],"supported")

    def test_weak_and_invalid(self):
        self.assertIsNone(diagnose("a custom xyzabc")['primary'])
        self.assertEqual(diagnose("disk dolu")["primary"]["status"], "guide_only")
        for facts in [{"arbitrary":"log"},{"bytes_free":-1},{"inodes_free":False},{"same_environment":1}]:
            with self.assertRaises(ValueError):
                diagnose("ENOSPC",facts)
        for raw in [" ","x"*16385]:
            with self.assertRaises(ValueError):
                diagnose(raw)
