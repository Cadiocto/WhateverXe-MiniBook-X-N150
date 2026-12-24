# GPU-RUN012 — LinuxKPI DDI FMA / checked PCI config review patch

**Date:** 2026-12-25  
**Branch parent:** `faa84bd72d8018a50d30e195488e7ad0a75a8a3e`  
**Upstream base:** `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`  
**Target file blob:** `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`  
**Review patch:** `gpu-n150/patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch`

## Changes staged for review

- Owned wrappers request `DDI_FM_ACCCHK_CAPABLE` during DDI attach before `pci_config_setup()`; the immediate parent capability is checked first. Returned capability and the child's `ddi_fm_capable()` are verified.
- Foreign wrappers only observe an existing child FMA capability; they never initialize or finalize another driver's FMA handle.
- `ddi_fm_fini()` is tracked with `lp_fm_initialized`, invoked only in attach/detach-context cleanup, and guarded away from the last-reference destructor.
- Central `lkpi_cfg_read/write` accessors now call `ddi_check_acc_handle()` after each actual config transaction on a FLAGERR handle; any check failure latches `lp_cfg_fault`, fails the caller and refuses later config I/O.
- Header-type and PCIe extended-space reads in `lkpi_pci_new()` now use the checked accessors. The extended config window is exposed only for the 0x100 probe and falls back to 256 bytes when the probe returns all ones.
- Attach failure, config setup failure, config access failure, ID mismatch and normal detach paths release an owned FMA handle explicitly before the wrapper's final put.

## Static tests and pinned apply check

Added a 10-case source-patch contract test under `gpu-n150/tests/`. The strict host workflow now runs it and executes `git apply --check` against the pinned DRM checkout prepared at the exact upstream base. The runner also records the patch SHA-256. These checks are host-side patch validation, not native OpenIndiana compilation.

Runner: `gpu-n150/tests/run-lkpi-fma-config-patch-tests.sh`.

## Qualification boundary

This patch has not been applied to a full upstream worktree, has not been compiled with the native OpenIndiana compiler/headers, and has not run on hardware. Host static source tests and `git apply --check` do not establish ABI or DDI runtime behavior. No upstream files were modified. The candidate is in `patches/review/` and is not included in production A1 source staging.

## Important unresolved integration gates

This is not the complete P0 fix:
1. Bus Master ownership still requires the separate model in `adln_busmaster_owner.c` to be wired into `struct lkpi_pdev` with proper serialization and a checked illumos API.
2. i915 must quiesce/wedge all GTs and drain requests before checked release; the release must occur before engine/GEM/DMA backing frees.
3. `lkpi_pci_detach()` and probe-failure unwind must gate `lkpi_devres_release_all()`, BAR unmap, config/FMA teardown and final reference release on verified safe Bus Master state. A sticky config fault/unknown ownership must retain device/module lifetime in quarantine.
4. Existing Linux void `pci_set_master/clear_master/disable_device` APIs are not sufficient for error propagation; the illumos-specific checked API and i915 error handling remain to be designed.
5. The DDI FMA negotiation behavior, include/ABI contract and all exit paths require native OpenIndiana compile/ABI inspection.

**Disposition:** review candidate only; PCI Bus Master/FMA/teardown P0 remains OPEN; physical attach/probe remains BLOCKED.
