# GPU-RUN012 — Run #35 FMA review patch test-harness failure and correction

**Run:** [51680180794](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680180794)  
**Source commit:** `6b9ce1dc478fbe379c946df38fb7b67e837d2ca7`  
**Date:** 2026-12-25

## Result

Run #35 failed at the host workflow's FMA review-patch static test step. Eight of ten static tests passed. Two failed with `ValueError: substring not found` because the test attempted to locate `lkpi_pci_new` and `lkpi_intel_stolen(pdev)` function/context labels that were not present in the compact changed hunks of the unified diff. The test stopped before `git apply --check` and before source-pair replay. This run does **not** show a source patch application failure or native failure; it is a test-selector defect and the actual patch apply result remains pending.

## Correction

The test now checks global ordering of the actual added call strings:
- `lkpi_pci_fm_init(lp, dip, foreign)` occurs before `pci_config_setup(dip, &pdev->lkpi_cfg)`.
- In the diff tail beginning at the ID-table mismatch hunk, `pci_config_teardown(&pdev->lkpi_cfg)` occurs before `lkpi_pci_fm_fini(lp)`.

No source patch content was changed in this correction. Run #35 is retained as historical FAIL. The next strict host Run #36 will rerun the ten tests, then run `git apply --check` against the pinned upstream checkout.

**Disposition:** FMA/config P0 remains OPEN. No native compile, driver load, attach/probe, PCI config write or hardware test has occurred.
