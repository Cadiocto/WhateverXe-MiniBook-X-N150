#!/usr/bin/env python3
"""Targeted integrity test for the pinned C15 source-contract matrix."""
from pathlib import Path
import unittest
from c15_ffi_check import verify

class C15MatrixTests(unittest.TestCase):
    def test_committed_matrix(self):
        matrix = Path(__file__).resolve().parents[1] / "evidence/run012/c15-source-contract-matrix.json"
        result = verify(matrix)
        self.assertEqual(result["functions"], 142)
        self.assertEqual(result["argument_count_matches"], 142)
        self.assertEqual(result["facade_symbols_including_global"], 143)
        self.assertEqual(result["runtime_abi"], "UNVERIFIED")
        self.assertEqual(result["private_type_layout"], "UNVERIFIED")

if __name__ == "__main__":
    unittest.main()
