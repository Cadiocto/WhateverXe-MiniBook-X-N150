import unittest
from input11 import exercise


class Reader(unittest.TestCase):
    def test_exact_vuid(self):
        self.assertIn("wheel-init failures=6 coalesced-edges=0 split-edges=8 drag=800 parallel=800 USB removal isolated dz=1,-3",exercise())
