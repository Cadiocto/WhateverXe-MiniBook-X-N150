#!/usr/bin/env python3
"""Unit tests for exact .o/.d sibling pairing and fail-closed tree scans."""
from pathlib import Path
import tempfile
import unittest

from object_dep_pairs import check_link_object_inputs, check_pair_names, scan_tree


class ObjectDepPairTests(unittest.TestCase):
    def test_exact_sibling_pairs_pass(self):
        result = check_pair_names(
            ["drm_core/obj64/obj/a.o", "i915n/display64/obj/b.o"],
            ["drm_core/obj64/obj/a.d", "i915n/display64/obj/b.d"],
        )
        self.assertEqual(result["result"], "PASS")
        self.assertEqual(result["pair_count"], 2)

    def test_missing_depfile_is_rejected(self):
        result = check_pair_names(["obj/a.o"], [])
        self.assertEqual(result["result"], "FAIL")
        self.assertEqual(result["missing_depfiles"], ["obj/a.d"])

    def test_orphan_depfile_is_rejected(self):
        result = check_pair_names([], ["obj/a.d"])
        self.assertEqual(result["result"], "FAIL")
        self.assertEqual(result["orphan_depfiles"], ["obj/a.d"])

    def test_mixed_missing_and_orphan_is_rejected(self):
        result = check_pair_names(["obj/a.o"], ["obj/b.d"])
        self.assertEqual(result["result"], "FAIL")
        self.assertEqual(result["missing_depfiles"], ["obj/a.d"])
        self.assertEqual(result["orphan_depfiles"], ["obj/b.d"])

    def test_missing_output_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            result = scan_tree(Path(temp) / "absent")
        self.assertEqual(result["result"], "FAIL")
        self.assertIn("object output root is missing", result["errors"])

    def test_linker_arguments_must_match_exact_expected_object_set(self):
        cwd = "/tmp/work/input/pair/A0/usr/src/uts/intel/linuxkpi"
        inventory = ["linuxkpi/obj64/obj/a.o", "linuxkpi/obj64/obj/b.o"]
        args = ["/usr/bin/ld", "-m", "-o", "linuxkpi",
                "/tmp/work/input/pair/A0/usr/src/uts/intel/linuxkpi/obj64/obj/a.o",
                "/tmp/work/input/pair/A0/usr/src/uts/intel/linuxkpi/obj64/obj/b.o"]
        result = check_link_object_inputs(args, cwd, inventory, "linuxkpi/obj64/")
        self.assertEqual(result["result"], "PASS")
        self.assertEqual(result["linked_count"], 2)

    def test_unlinked_or_wrong_module_objects_are_rejected(self):
        cwd = "/tmp/work/input/pair/A0/usr/src/uts/intel/linuxkpi"
        inventory = ["linuxkpi/obj64/obj/a.o", "linuxkpi/obj64/obj/b.o",
                     "i915n/headless64/obj/driver.o"]
        args = ["/usr/bin/ld", "-m", "-o", "linuxkpi",
                "/tmp/work/input/pair/A0/usr/src/uts/intel/linuxkpi/obj64/obj/a.o",
                "/tmp/work/input/pair/A0/usr/src/uts/intel/i915n/headless64/obj/driver.o"]
        result = check_link_object_inputs(args, cwd, inventory, "linuxkpi/obj64/")
        self.assertEqual(result["result"], "FAIL")
        self.assertIn("linuxkpi/obj64/obj/b.o", result["missing"])
        self.assertIn("i915n/headless64/obj/driver.o", result["wrong_module"])

    def test_untracked_link_object_is_rejected(self):
        cwd = "/tmp/work/input/pair/A0/usr/src/uts/intel/linuxkpi"
        args = ["/usr/bin/ld", "-m", "-o", "linuxkpi",
                "/tmp/work/input/pair/A0/usr/src/uts/intel/linuxkpi/obj64/obj/ghost.o"]
        result = check_link_object_inputs(args, cwd, ["linuxkpi/obj64/obj/a.o"], "linuxkpi/obj64/")
        self.assertEqual(result["result"], "FAIL")
        self.assertIn("linuxkpi/obj64/obj/ghost.o", result["untracked"])

    def test_empty_files_and_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.o").write_bytes(b"object")
            (root / "a.d").write_bytes(b"")
            (root / "b.o").symlink_to(root / "a.o")
            (root / "b.d").write_text("b.o: b.c\n")
            result = scan_tree(root)
        self.assertEqual(result["result"], "FAIL")
        self.assertEqual(result["empty_depfiles"], ["a.d"])
        self.assertEqual(result["symlink_objects"], ["b.o"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
