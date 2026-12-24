#!/usr/bin/env python3
"""Static contract tests for review patch 0010; not a native DDI test."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch"
TARGET = "usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c"


class LkpiFmaConfigPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.added = "\n".join(line[1:] for line in cls.patch.splitlines()
                              if line.startswith("+") and not line.startswith("+++"))

    def test_patch_is_one_file_against_expected_upstream_path(self):
        self.assertEqual(self.patch.count("diff --git "), 1)
        self.assertIn(f"diff --git a/{TARGET} b/{TARGET}", self.patch)

    def test_fma_setup_precedes_owned_config_setup(self):
        new_region = self.patch[self.patch.index("lkpi_pci_new"):]
        self.assertLess(new_region.index("lkpi_pci_fm_init(lp, dip, foreign)"),
                        new_region.index("pci_config_setup(dip, &pdev->lkpi_cfg)"))

    def test_parent_and_child_accchk_are_verified(self):
        self.assertIn("ddi_fm_capable(parent) & DDI_FM_ACCCHK_CAPABLE", self.added)
        self.assertIn("ddi_fm_capable(dip) & DDI_FM_ACCCHK_CAPABLE", self.added)

    def test_foreign_wrapper_only_observes_existing_fma(self):
        self.assertIn("if (foreign)", self.added)
        self.assertIn("Observe existing FMA capability", self.added)
        self.assertIn("if (!lp->lp_fm_initialized)", self.added)

    def test_flagerr_access_handle_is_checked_after_reads_and_writes(self):
        self.assertEqual(self.added.count("ddi_check_acc_handle(dev->lkpi_cfg)"), 2)
        self.assertIn("__atomic_store_n(&lp->lp_cfg_fault, 1", self.added)

    def test_config_error_is_sticky_and_fail_closed(self):
        self.assertGreaterEqual(self.added.count("__atomic_load_n(&lp->lp_cfg_fault"), 2)
        self.assertGreaterEqual(self.added.count("goto config_error;"), 2)

    def test_direct_initial_reads_are_replaced(self):
        self.assertIn("-\tpdev->hdr_type = pci_config_get8", self.patch)
        self.assertIn("-\t    pci_config_get32(pdev->lkpi_cfg", self.patch)
        self.assertIn("+\tif (pci_read_config_byte(pdev, PCI_CONF_HEADER", self.patch)
        self.assertIn("+\t\tif (pci_read_config_dword(pdev, LKPI_PCI_CFG_SIZE", self.patch)

    def test_extended_config_probe_falls_back_to_conventional_space(self):
        self.assertIn("if (ext_header == ~0U)", self.added)
        self.assertIn("pdev->cfg_size = LKPI_PCI_CFG_SIZE;", self.added)

    def test_fma_fini_helper_precedes_destructor_and_destructor_asserts_fini(self):
        helper_fini = self.patch.index("ddi_fm_fini(lp->lp_pdev.dev.lkpi_dip)")
        destructor = self.patch.index("lkpi_pci_free(struct lkpi_pdev *lp)")
        self.assertLess(helper_fini, destructor)
        self.assertIn("+\tASSERT(!lp->lp_fm_initialized);", self.patch)

    def test_id_mismatch_path_tears_down_config_before_fma_fini(self):
        id_start = self.patch.index("if (id == NULL)")
        id_end = self.patch.index("lkpi_intel_stolen(pdev);", id_start)
        block = self.patch[id_start:id_end]
        self.assertLess(block.index("pci_config_teardown"), block.index("lkpi_pci_fm_fini(lp)"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
