#!/usr/bin/env python3
"""Static host tests for the three exact CTF flag/COMPILE.tu qualification targets."""
import unittest
from ctf_flags_validation import TARGETS


class CtfFlagsTargetTableTests(unittest.TestCase):
    def test_exact_three_targets_and_flag_fragments(self):
        self.assertEqual(set(TARGETS), {"drm_core", "linuxkpi", "drm_helpers"})
        self.assertEqual(TARGETS["drm_core"]["flags_fragment"],
                         "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh")
        self.assertEqual(TARGETS["linuxkpi"]["flags_fragment"],
                         "usr/src/uts/common/io/linuxkpi/flags.sh")
        self.assertEqual(TARGETS["drm_helpers"]["flags_fragment"],
                         "usr/src/uts/common/io/drm_helpers/flags.sh")

    def test_object_basenames_and_source_modes_are_explicit(self):
        self.assertEqual(TARGETS["drm_core"]["basename"], "drm_facade_ctf")
        self.assertEqual(TARGETS["linuxkpi"]["basename"], "lkpi_cpu")
        self.assertEqual(TARGETS["drm_helpers"]["basename"], "drm_mm")
        self.assertEqual(TARGETS["drm_core"]["source_mode"], "direct")
        self.assertEqual(TARGETS["linuxkpi"]["source_mode"], "direct")
        self.assertEqual(TARGETS["drm_helpers"]["source_mode"], "staged")
        for spec in TARGETS.values():
            self.assertTrue(spec["source_rel"])
            self.assertTrue(spec["object_rel"])

    def test_helpers_uses_pinned_four_file_source_staging(self):
        import pathlib
        import ctf_flags_validation
        source = pathlib.Path(ctf_flags_validation.__file__).read_text(encoding="utf-8")
        self.assertIn('usr/src/uts/common/io/drm_helpers/prepare-sources.sh', source)
        self.assertIn('real pinned prepare-sources.sh failed', source)
        self.assertIn('expected = sorted([', source)
        self.assertIn('"drivers/gpu/drm/drm_mm.c"', source)
        self.assertIn('"include/drm/drm_mm.h"', source)
        self.assertIn('file_sha(source) == file_sha(origin)', source)
        self.assertNotIn('shutil.copyfile(origin, source)', source)

    def test_host_smoke_shim_does_not_change_recorded_target_argv(self):
        import pathlib
        source = pathlib.Path(__file__).with_name("ctf_flags_validation.py").read_text(
            encoding="utf-8")
        self.assertIn('host-illumos-prologue-stub.h', source)
        self.assertIn('replace illumos-only LKPI prologue with empty host stub', source)
        self.assertIn('"positive_argv": positive', source)
        self.assertIn('"negative_argv": negative', source)
        self.assertIn('original prologue path remains in exact recorded argv', source)

    def test_pinned_gate_ddi_mapfile_is_required_and_hash_pinned(self):
        import pathlib
        source = pathlib.Path(__file__).with_name("ctf_flags_validation.py").read_text(
            encoding="utf-8")
        self.assertIn('DDI_MAPFILE_SHA256 = "3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b"', source)
        self.assertIn('os.environ.get("DDI_MAPFILE")', source)
        self.assertIn('file_sha(ddi_mapfile) == DDI_MAPFILE_SHA256', source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
