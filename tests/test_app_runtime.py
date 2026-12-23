import unittest
from tools.app_runtime import ROOT, index


class AppRuntimeTest(unittest.TestCase):
    def test_official_runtime_index(self):
        self.assertEqual((ROOT / 'runtime.json').read_text(), index())
