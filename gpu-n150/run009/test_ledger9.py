import unittest,ledger9


class Toolchain(unittest.TestCase):
    def test_select(self):
        p='llvm-config found: YES (/usr/bin/llvm-config) '
        log=p+'21.1.8\nFound ninja-1.12.1 at /test\n'
        self.assertEqual(ledger9.toolkit(log+log),{'LLVM':'21.1.8','Ninja':'1.12.1'})
        self.assertEqual(ledger9.toolkit('unknown'),{})
        with self.assertRaises(ValueError):
            ledger9.toolkit(log+p+'12.0.0')
