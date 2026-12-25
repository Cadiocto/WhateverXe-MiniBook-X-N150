# GPU-RUN012 — Project Owner stop checkpoint and independent source audit

**Date:** 2026-12-25  
**Authorized branch:** `agent/oi-intel-n150-gpu`  
**Journal publication commit:** `e2c5c065c8828f0f0649bd0c77c6bdc3507a8e68`  
**Pinned DRM upstream:** `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`  
**Pinned illumos-gate:** `illumos/illumos-gate@c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`

## 1. Owner instruction and scope

Project Owner ordered: stop the current session and update the journals before moving to a new agent/session. This note records the state and independent review performed immediately before stopping. It does not authorize hardware work, a native build, a production patch integration, or a change to the pinned upstream repositories.

No coding-agent handoff package was generated. The authorized repository branch remains the existing project branch.

## 2. Evidence revalidation

The review package's `MANIFEST.json` was checked against every listed file:

- Manifest entries checked: **12/12 SHA-256 matches**.
- Standalone PCI Bus Master ownership model: **19/19 PASS** (GCC C99 / UBSan model tests).
- LinuxKPI FMA / checked-config static contract tests: **10/10 PASS**.

These results establish integrity of the reviewed package and passing host-side model/static tests only. They do not establish native OpenIndiana compilation, DDI FMA runtime behavior, PCI config transaction correctness on target hardware, or safe device teardown.

The latest recorded strict host pipeline checkpoint remains Run #37 / `51681215008`, SUCCESS, `INPUTS_ONLY`, with no native guest build in that run. Its artifact is recorded in `GPU-STATE.md`.

## 3. FMA / checked PCI config review

Candidate:
`gpu-n150/patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch`

Pinned upstream source:
`usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c`, blob `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`.

The candidate's intended changes are:

1. Negotiate owned-device `DDI_FM_ACCCHK_CAPABLE` before `pci_config_setup()`.
2. Do not initialize/finalize FMA for foreign wrappers.
3. Route header-type and extended-config reads through checked PCI config accessors.
4. Call `ddi_check_acc_handle()` after config transactions and latch a sticky `lp_cfg_fault`.
5. Track the owned FMA initialization and finalize it in attach/detach-context cleanup, not in the last-reference destructor.
6. Refuse later config I/O after a latched access fault.

### Review correction

An initial concern that the all-ones extended-config probe left `cfg_size` at 4096 bytes was incorrect. The patch explicitly restores `pdev->cfg_size = LKPI_PCI_CFG_SIZE` (256 bytes) when `ext_header == ~0U`. This concern is withdrawn; no code change is justified for it.

### Qualification still missing

The patch remains in `patches/review/`, outside production A1 staging. The 10/10 static tests and pinned upstream `git apply --check` do not establish native ABI compatibility or correct FMA negotiation/cleanup at runtime. Native OpenIndiana compile and exit-path review remain mandatory.

## 4. i915 teardown source audit

Pinned source reviewed: `usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c`, `i915_gem.c`, `gem/i915_gem_pm.c`, `gt/intel_gt_pm.c`, and `gt/intel_gt.c` at the pinned DRM revision.

Observed normal remove ordering:

1. `i915_driver_remove()` obtains a runtime-PM wakeref and calls `i915_driver_unregister()`.
2. It synchronizes RCU.
3. It calls `i915_gem_suspend()`.
4. It removes GVT/display state, uninstalls IRQs, cancels HPD work and removes no-IRQ display state.
5. It calls `i915_gem_driver_remove()`.
6. It removes no-GEM display state and calls `i915_driver_hw_remove()`.
7. It releases the runtime-PM wakeref.

The GEM remove path includes `i915_gem_suspend_late()` and `intel_gt_driver_remove()`. GT suspend logic waits for idle; on timeout it wedges the GT and retires requests. This is relevant quiescence machinery, but it is not a complete checked PCI ownership-release protocol.

In particular, this audit did not establish a safe, error-reporting Bus Master clear/readback before resources are released. Existing Linux-facing `pci_clear_master()` / `pci_disable_device()` APIs are void and cannot by themselves propagate a DDI config/FMA failure to the detach gate. A failed or uncertain clear must not be treated as success.

## 5. P0 acceptance contract — unchanged

Before physical attach/probe can be considered:

- Integrate the standalone ownership state machine into the real LinuxKPI PCI wrapper with correct serialization.
- Preserve pre-existing firmware Bus Master state unless this driver explicitly claims it.
- Stop new submissions; wedge/stop engines; drain and prove all DMA-capable work is quiescent.
- Clear Bus Master only for a driver-owned claim, using checked config access and verified readback.
- Gate BAR unmap, DMA handle release, devres release, config/FMA teardown, wrapper release and module lifetime on verified safe state.
- Any FMA/config fault, uncertain ownership, failed write, failed readback or inability to prove quiescence must fail closed and retain the relevant resources and lifetime in quarantine. No freeing through an uncertain state.
- Add fault-injection tests for early failure, post-claim failure, successful remove, pre-existing MASTER, foreign wrapper, config read/write/FMA errors, readback mismatch, idempotence and unrelated PCI_COMMAND bit preservation.
- Native OpenIndiana compile/ABI validation and independent source review must pass before any hardware gate.

## 6. Explicit non-claims

During this review, no native build, driver load, PCI config write, BAR/MMIO access, DMA, GPU submission, attach/detach, or physical CHUWI operation was performed.

Therefore:
- P0 Bus Master / FMA / teardown integration: **OPEN**.
- LinuxKPI wiring of the ownership model: **NOT IMPLEMENTED / NOT VERIFIED**.
- Native compilation of the FMA patch: **NOT RUN**.
- Driver attach/probe and physical hardware qualification: **BLOCKED / NOT TESTED**.
- Display/KMS, 2D, Mesa/3D and VA-API: **NOT TESTED**.

## 7. Next-session instructions

Start from the current authorized branch and read this report plus the new top checkpoint in `GPU-STATE.md`. Do not assume that host PASS closes P0. Continue with the LinuxKPI integration and teardown/quarantine design, keeping the pinned upstream repositories read-only and preserving all DMA/IOMMU and PCI ownership safety invariants.
