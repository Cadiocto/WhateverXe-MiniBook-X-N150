#!/usr/bin/env python3
"""Verify the final static inspector independently checks collected .o/.d pairs."""
import json
from pathlib import Path
import tempfile
import unittest

import inspect_a01


class InspectorObjectDepPairTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="gpu-a01-inspector-pairs-")
        self.root = Path(self.temp.name)
        inspect_a01.O = self.root / "outputs"
        self.output = inspect_a01.O / "A0"
        self.output.mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def write_inventory(self, objects, depfiles, source_report=None):
        prefix = "usr/src/uts/intel/"
        (self.output / "all-module-object-files.sha256").write_text(
            "".join("0" * 64 + "  " + prefix + item + "\n" for item in objects))
        (self.output / "dependency-files.sha256").write_text(
            "".join("0" * 64 + "  " + prefix + item + "\n" for item in depfiles))
        if source_report is None:
            from object_dep_pairs import check_pair_names
            source_report = check_pair_names(objects, depfiles)
        (self.output / "object-dependency-pairs.json").write_text(json.dumps(source_report))

    def test_exact_pairs_are_accepted_by_independent_inspector(self):
        self.write_inventory(["linuxkpi/obj64/obj/a.o"], ["linuxkpi/obj64/obj/a.d"])
        result = inspect_a01.verify_object_dep_pairs("A0")
        self.assertEqual(result["result"], "PASS")
        self.assertEqual(result["pair_count"], 1)

    def test_missing_depfile_is_rejected(self):
        self.write_inventory(["linuxkpi/obj64/obj/a.o"], [])
        with self.assertRaisesRegex(RuntimeError, "collector found incomplete"):
            inspect_a01.verify_object_dep_pairs("A0")

    def test_orphan_depfile_is_rejected(self):
        self.write_inventory([], ["linuxkpi/obj64/obj/a.d"])
        with self.assertRaisesRegex(RuntimeError, "collector found incomplete"):
            inspect_a01.verify_object_dep_pairs("A0")

    def test_mismatched_collector_counts_are_rejected(self):
        from object_dep_pairs import check_pair_names
        forged = check_pair_names(["linuxkpi/obj64/obj/a.o"], ["linuxkpi/obj64/obj/a.d"])
        forged["object_count"] = 99
        self.write_inventory(["linuxkpi/obj64/obj/a.o"], ["linuxkpi/obj64/obj/a.d"],
                             source_report=forged)
        with self.assertRaisesRegex(RuntimeError, "collector and independent"):
            inspect_a01.verify_object_dep_pairs("A0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
