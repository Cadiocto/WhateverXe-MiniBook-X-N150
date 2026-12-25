#!/usr/bin/env python3
"""Static contract tests for production patch 0010; not a native DDI test."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "patches/0010-linuxkpi-ddi-fma-checked-pci-config.patch"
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
        fma_call = self.patch.index("lkpi_pci_fm_init(lp, dip, foreign)")
        config_setup = self.patch.index("pci_config_setup(dip, &pdev->lkpi_cfg)")
        self.assertLess(fma_call, config_setup)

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
        block = self.patch[id_start:]
        self.assertLess(block.index("pci_config_teardown"), block.index("lkpi_pci_fm_fini(lp)"))


    def test_ddi_init_uses_void_api_and_inout_capability_mask(self):
        call = self.added.index("ddi_fm_init(dip, &fmcap, NULL);")
        requested = self.added.index("fmcap = DDI_FM_ACCCHK_CAPABLE;")
        accepted = self.added.index("if ((fmcap & DDI_FM_ACCCHK_CAPABLE) == 0)")
        self.assertLess(requested, call)
        self.assertLess(call, accepted)
        self.assertNotIn("fmcap = ddi_fm_init", self.added)

    def test_parent_accchk_is_checked_before_child_initialization(self):
        parent = self.added.index("parent = ddi_get_parent(dip);")
        parent_cap = self.added.index("ddi_fm_capable(parent) & DDI_FM_ACCCHK_CAPABLE")
        init = self.added.index("ddi_fm_init(dip, &fmcap, NULL);")
        self.assertLess(parent, parent_cap)
        self.assertLess(parent_cap, init)

    def test_fma_finalization_is_guarded_and_not_in_final_put_context(self):
        guard = self.added.index("if (!lp->lp_fm_initialized)")
        fini = self.added.index("ddi_fm_fini(lp->lp_pdev.dev.lkpi_dip)")
        clear = self.added.index("lp->lp_fm_initialized = false;", fini)
        destructor = self.patch.index("lkpi_pci_free(struct lkpi_pdev *lp)")
        self.assertLess(guard, fini)
        self.assertLess(fini, clear)
        self.assertLess(fini, destructor)
        self.assertIn("+\tASSERT(!lp->lp_fm_initialized);", self.patch)

    def test_config_error_setup_error_and_id_mismatch_release_fma(self):
        setup = self.patch.index("if (pci_config_setup(dip, &pdev->lkpi_cfg) != DDI_SUCCESS)")
        self.assertGreater(self.patch.index("lkpi_pci_fm_fini(lp);", setup), setup)
        config_error = self.patch.index("+config_error:")
        config_teardown = self.patch.index("pci_config_teardown(&pdev->lkpi_cfg);", config_error)
        config_fini = self.patch.index("lkpi_pci_fm_fini(lp);", config_error)
        self.assertLess(config_teardown, config_fini)
        id_mismatch = self.patch.index("if (id == NULL)")
        self.assertGreater(self.patch.index("lkpi_pci_fm_fini(lp);", id_mismatch), id_mismatch)
        release_hunk = self.patch.index("@@ -1242,8 +1345,9 @@")
        release_fini = self.patch.index("+\tlkpi_pci_fm_fini(lp);", release_hunk)
        self.assertGreater(release_fini, release_hunk)

    def test_checked_config_fault_is_sticky_and_blocks_future_io(self):
        self.assertEqual(self.added.count("ddi_check_acc_handle(dev->lkpi_cfg)"), 2)
        self.assertEqual(self.added.count("__atomic_store_n(&lp->lp_cfg_fault, 1"), 2)
        self.assertGreaterEqual(self.added.count("__atomic_load_n(&lp->lp_cfg_fault"), 2)
        self.assertIn("return (-EIO);", self.added)

if __name__ == "__main__":
    unittest.main(verbosity=2)
