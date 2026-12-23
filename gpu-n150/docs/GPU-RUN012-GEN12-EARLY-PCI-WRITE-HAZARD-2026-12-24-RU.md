# GPU-RUN012 — Gen12 early-failure PCI configuration write hazard

**Timestamp UTC:** 2026-12-23T20:57:15Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Run #10:** `51434382449`  
**Request SHA:** `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`  
**Job:** `158935265936`

## Current run status

Last live poll: host/request/QEMU/KVM/input staging steps 1–8 PASS; the only OpenIndiana guest step 9 IN PROGRESS; post-VM KVM verification, independent host inspector, seal and artifacts pending. No new guest is started. Active log URL currently returns BlobNotFound; no guest result is assumed.

## Pinned source audit — control flow

All source references below are pinned to `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`.

1. PCI ID `8086:46D4` is part of `INTEL_RPLS_IDS` in `usr/src/contrib/linux/include/drm/intel/pciids.h`.
2. `usr/src/contrib/linux/drivers/gpu/drm/i915/i915_pci.c` blob `82415af47d54088bb01e8eafc3079acf1c911dcb` binds `INTEL_RPLS_IDS` to `adl_s_info`; that device info uses `GEN12_FEATURES` and `INTEL_ALDERLAKE_S`.
3. `usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c` blob `95ff771ffc7d9b57022b2d70e24fba11ca31123b` has the illumos support guard `GRAPHICS_VER < 6 || GRAPHICS_VER > 9` before early driver probe. Gen12 is rejected there.
4. `usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c` blob `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`: `pci_disable_device()` invokes `pci_clear_master()`; `lkpi_pci_command()` reads PCI_COMMAND and writes it if clearing `PCI_COMMAND_MASTER` changes the value.

Therefore the current Gen12 rejection path is not a guaranteed read-only refusal: if Bus Master is already set, the path can clear it through PCI configuration space. This is a source control-flow fact only; no CHUWI execution is claimed.

## Safety disposition

Do not load, attach or probe the device using the current path. Simply widening the generation guard is prohibited. Before any hardware attach, implement a distinct pre-ownership rejection path with no PCI config writes, prove PCI lease/ownership and resource acquisition, and review the separate post-ownership cleanup/release order. Preserve the device allowlist, DMA/IOMMU, GGTT/PPGTT, submission/fence, reset, detach and rollback invariants.

No code change to `i915_driver.c` or `lkpi_pci.c` was made by this source audit; Run #10 remains on its immutable checkout.

## Additional evidence

The user-provided handoff ZIP was read from its exact mounted path and all 12 entries in its root `SHA256SUMS.txt` passed SHA-256 verification.

## Next stages

After Run #10, inspect A0 acceptance before A1 start; then host inspection, actual KVM receipt, seal, artifact SHA and all inner checksums. Stage B will also need Rust object/source callsite evidence, exact runtime ABI/private CTF and DDI/devmap gaps closed before load/attach.

**A0/A1:** NOT YET ACCEPTED. **Kernel runtime ABI:** UNVERIFIED. **Load/attach:** NOT RUN. **Display/KMS/2D/3D/VA:** NOT TESTED. **Physical CHUWI:** NOT TESTED.


## Source identity correction — 2026-12-23T20:59:44Z

The earlier paragraph describing `8086:46D4` as an `INTEL_RPLS_IDS` entry assigned to `adl_s_info` was inaccurate. Exact pinned-source read-back establishes:
- `pciids.h` blob `e32ef763427c7b25d5209254b8fc0caa1170421a`: `INTEL_ADLN_IDS` (comment `ADL-N`) contains `0x46D4`; `INTEL_RPLS_IDS` is a separate subsequent group.
- `i915_pci.c` blob `82415af47d54088bb01e8eafc3079acf1c911dcb`: `INTEL_ADLN_IDS(INTEL_VGA_DEVICE, &adl_p_info)`.
- `adl_p_info` is `GEN12_FEATURES` + `PLATFORM(INTEL_ALDERLAKE_P)`, `ppgtt_size=48`, `dma_mask_size=39`.
The actual conclusion remains that Gen12 is rejected by the illumos `GRAPHICS_VER > 9` guard and the early failure calls `pci_disable_device()`, whose current LinuxKPI implementation can clear PCI bus-master state. This is a pinned-source control-flow finding; it has not executed on CHUWI.


## Conditional display-console attach path review — 2026-12-23T21:03:03Z

- The qualified A1 guest build includes both `headless` and `display` i915n variants (source `guest_a01.sh`, immutable request checkout `86a621e...`, lines 284–290). This confirms that the display-specific attach code is part of the compiled candidate, not yet that it is safe on N150.
- In pinned DRM source `i915_illumos.c` blob `1b96236486302c0df37add72dff3647023f117cb`, `i915n_attach()` calls `i915n_con_attach_early(dip)` before `lkpi_pci_attach()` performs PCI-ID lookup and invokes probe. On probe failure, it calls `i915n_con_attach_undo(dip)`.
- In `i915_illumos_con.c` blob `1bd5c18c597c1e67b80e159e107a90ab078a54aa`, `con_wanted()` tests Intel vendor, instance range, an assigned BAR2 interval containing the entire loader framebuffer, and a 32-bit RGB layout. Its code comment says BAR2 is the mappable GGTT aperture on Gen6–Gen9.5; it does not explicitly test the ADL-N PCI ID or graphics generation. Whether an N150 node passes the range predicate is unknown until read-only target inventory provides exact BAR2 and boot-framebuffer intervals.
- Pinned Gate `gfxp_fb.c` blob `0d2d1fe1defaeeb69bc706e24903759951b78801`: `gfxp_fb_attach()` establishes softc, calls `gfxp_check_for_console()`, and publishes `primary-controller`; `gfxp_bm_attach()` only sets callbacks. Pinned `gfxp_bitmap.c` blob `e2668b24db5fc71d31f7894d791b17f409ee233b` maps the boot framebuffer and allocates its shadow only in `bitmap_devinit()` via `VIS_DEVINIT`; devmap is separately documented in that Gate source as not currently working.
- The intended failure rollback removes the early console minor and calls `gfxp_fb_detach()` before consconfig opens it (the driver source explicitly says consconfig waits for this decision); no pre-probe framebuffer mapping has been proven. This is a conditional ownership/timing boundary, not a finding that the target has actually taken over the console.
- Stage B/C requirement: before widening Gen12 support or allowing display attach, prove the exact driver match/instance, boot-fb interval, BAR2 role and bounds, console wait/undo ordering, property rollback and no early framebuffer mapping; add host-model regressions for matching and rejection boundaries. Do not rely on the Gen6–Gen9.5 comment as an N150 contract.
