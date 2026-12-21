#!/usr/bin/env python3
"""Targeted integrity test for the pinned C15 source-contract matrix v2."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from c15_ffi_check import verify


class C15MatrixTests(unittest.TestCase):
    def test_committed_matrix(self):
        matrix = Path(__file__).resolve().parents[1] / "evidence/run012/c15-source-contract-matrix.json"
        document = json.loads(matrix.read_text(encoding="utf-8"))
        result = verify(matrix)
        self.assertEqual(result["functions"], 142)
        self.assertEqual(result["argument_count_matches"], 142)
        self.assertEqual(result["facade_symbols_including_global"], 143)
        self.assertEqual(result["runtime_abi"], "UNVERIFIED")
        self.assertEqual(result["private_type_layout"], "UNVERIFIED")

        # Keep negative contract checks within this one stable TestCase ID.
        mutations = (
            ("missing-c-prototype", lambda x: x["entries"][0]["c"].pop("prototype")),
            ("rust-prototype", lambda x: x["entries"][0]["rust_binding"].update(prototype="x")),
            ("wrong-return", lambda x: x["entries"][0]["rust_definition"].update(return_type="u8")),
            ("wrong-pointer", lambda x: x["entries"][0]["rust_binding"]["parameters"].__setitem__(0, "*const dev_info_t")),
            ("wrong-c-type", lambda x: x["entries"][0]["c"]["parameters"].__setitem__(2, "int size")),
            ("unknown-symbol", lambda x: x["entries"][0].update(name="unexpected_symbol")),
            ("truncated-ddi", lambda x: x["external_dependencies"].update(
                pinned_revision=x["external_dependencies"]["pinned_revision"][:-1])),
            ("wrong-ddi", lambda x: x["external_dependencies"].update(pinned_revision="0" * 40)),
            ("wrong-rust-blob", lambda x: next(iter(x["evidence_sources"]["rust_sources"].values())).update(blob="0" * 40)),
            ("flat-rust-blob", lambda x: x["evidence_sources"]["rust_sources"].update(
                {next(iter(x["evidence_sources"]["rust_sources"])): "0" * 40})),
            ("schema-v1", lambda item: item.__setitem__("schema", "oi-intel-n150-c15-rust-ffi-source-contract/v1")),
            ("wrong-tree", lambda item: item["source_identity"].__setitem__("tree", "0" * 40)),
            ("argument-count", lambda item: item["entries"][0]["argument_count"].__setitem__("definition", 999)),
            ("duplicate-name", lambda item: item["entries"][1].__setitem__("name", item["entries"][0]["name"])),
            ("promoted-runtime", lambda item: item["gates"].__setitem__("runtime_abi", "PASS")),
        )
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / "matrix.json"
            for label, mutate in mutations:
                changed = copy.deepcopy(document)
                mutate(changed)
                candidate.write_text(json.dumps(changed), encoding="utf-8")
                with self.subTest(contract=label), self.assertRaises(AssertionError):
                    verify(candidate)


if __name__ == "__main__":
    unittest.main()
