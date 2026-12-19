import unittest
from gem11 import exercise


class GEM(unittest.TestCase):
    def test_handler_and_last_close(self):
        self.assertEqual(exercise(),'GEM_CREATE 0xc010645b calls=643 reads=128 alloc=515 free=515 put=641 copyout-held-until-close=128 PASS\n')
