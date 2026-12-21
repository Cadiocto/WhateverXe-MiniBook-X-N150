# ADL-N / Intel 46D4 — platform, memory and display integration map

**Scope:** source-only review against `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`. No alias, probe, attach,
Gen12 guard, target build, module load, VM, firmware, panel, power or hardware
operation was changed or performed. This file records verified integration
facts and explicit unknowns; it is not a qualification PASS.

## 1. Linux upstream support already vendored

The pinned Linux-derived i915 has an explicit ADL-N device family:

- `usr/src/contrib/linux/include/drm/intel/pciids.h`, blob
  `e32ef763427c7b25d5209254b8fc0caa1170421a`: `INTEL_ADLN_IDS` contains
  `46D0`, `46D1`, `46D2`, `46D3`, `46D4`.
- `usr/src/contrib/linux/drivers/gpu/drm/i915/i915_pci.c`, blob
  `82415af47d54088bb01e8eafc3079acf1c911dcb`: maps `INTEL_ADLN_IDS` to
  `adl_p_info`.
- `adl_p_info` uses `GEN12_FEATURES`, `PLATFORM(INTEL_ALDERLAKE_P)`,
  engine mask RCS0/BCS0/VECS0/VCS0/VCS2, 48-bit PPGTT and 39-bit DMA mask.
  Its graphics IP is Gen12.0 (no 12.70 override).
- `GEN12_FEATURES` inherits `GEN_DEFAULT_REGIONS`, which includes system
  memory and `INTEL_REGION_STOLEN_SMEM`.
- `HAS_LMEMBAR_SMEM_STOLEN` is gated at graphics IP >= 12.70 in
  `i915_drv.h`, blob `844ed79e72114eafc0d6834d9f724ddd92813684`. ADL-N
  12.0 therefore does not select the Meteor Lake 12.70+ LMEMBAR stolen-memory
  path.

This proves that the vendored Linux i915 source contains ADL-N platform data.
It does **not** prove that the illumos DDI, memory-resource, IRQ, reset,
power-management or probe environment is ready to run it.

## 2. illumos integration remains intentionally inactive

- `usr/src/uts/intel/io/i915n/i915n.aliases`, pinned blob
  `d058f97f933685077843fd488ec31cbc4c983d1c`, has no `46D4` alias.
  It is unchanged. No PCI alias or ID table was edited.
- `i915_illumos_force_no_display()` remains the existing per-node
  `i915n-force-no-display`, `i915n-no-display-device-ids` and
  `i915n-no-display-generations` policy. It was not changed; Gen12/display
  guards remain in force.
- No source change enables i915n for 46D4. The upstream patch series remains
  staged only in this repository pending explicit Owner write permission.

## 3. Concrete GEM/GTT integration gaps found

### 3.1 Reservation ownership — patch 0001 prepared

The separate patch note
`gpu-n150/docs/DRM-GEM-RESERVATION-OWNER.md` records the proven GEM accounting
defect in `GemCore::create_reserved()` and `GemCore::charge_reserved()`.
The actual unified diff is
`gpu-n150/patches/0001-gem-reservation-owner-guard.patch`. It is pinned to
upstream `f65a9df...` and not applied externally. Host reference/source
contract tests reported 9/9 PASS; the Rust helper test itself and a full
upstream Rust compile have not run in this host.

### 3.2 Stolen-system-memory resource discovery — confirmed ADL-N gap, decoder unresolved

- `usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c`, blob
  `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`, contains
  `lkpi_intel_gen()` only for the Gen6, Gen7, Gen8 and Gen9 device-ID tables.
  `0x46D4` is absent, so it returns generation 0.
- `lkpi_intel_stolen()` logs the device as unknown and returns before reading
  GGC/BDSM. Consequently this LinuxKPI path leaves
  `intel_graphics_stolen_res` empty for ADL-N.
- The pinned i915 `i915_gem_stolen_smem_setup()` creates the
  `INTEL_REGION_STOLEN_SMEM` region from `intel_graphics_stolen_res`.
  ADL-N's `GEN12_FEATURES` includes that region. The LinuxKPI missing
  classification therefore blocks the ordinary ADL-N stolen-SMEM resource
  population / firmware-reserved stolen-memory integration.
- **Not patched yet:** the existing LinuxKPI reader uses PCI config offsets
  GGC 0x50 and BDSM 0x5c with a 32-bit BDSM mask. The Gen12 i915 register
  headers additionally define GGC as MMIO at 0x108040 and
  `GEN11_BDSM_MASK` as a 64-bit register mask. The MTL 12.70+ path reads
  GGC through `intel_uncore`, but ADL-N is 12.0 and uses the ordinary
  stolen-SMEM path. The exact ADL-N source, width and access path for GGC/BDSM
  must be proven before reusing the old PCI-config decoder or the MTL MMIO
  path. A speculative 46D4 ID-table addition could compute a false physical
  memory range, so no change has been made to `lkpi_intel_gen()`,
  `lkpi_intel_stolen()` or the attach path.
- Next evidence required: authoritative ADL-N register semantics for GGC,
  BDSM/DSMBASE, address width and GMS units; exact DDI-safe access path; host
  tests for all GMS encodings, zero/invalid fields, overflow and 64-bit base
  handling. Then prepare a separate inactive platform-memory patch without
  changing `i915n.aliases`, probe, attach or Gen12 guard.

## 4. DMA / IOMMU / BAR boundaries

- ADL-N i915 platform metadata says 39-bit DMA mask. LinuxKPI
  `dma_set_mask()` writes that mask to the device's DDI DMA attributes.
- `lkpi_dma.c` uses DDI DMA handles and cookies for scatter-gather/single
  mappings. The inspected path constrains physically reachable pages before
  DDI binding; this is conservative and must not be loosened without proving
  the OpenIndiana nexus/IOMMU translation and bounce-buffer semantics.
- BAR discovery and register mapping use `assigned-addresses`,
  `ddi_regs_map_setup()` and tracked `ddi_regs_map_free()` handles in
  `lkpi_pci.c`. Resource ownership, actual BAR sizes and safe GGTT aperture
  access on the owner kernel remain UNVERIFIED.
- No stolen-memory range, IOMMU mapping, BAR, GGTT/PPGTT entry, fence or DMA
  completion was accessed on the physical device.

## 5. GEM mmap / devmap boundary

`i915_illumos_mmap_offset()` in
`usr/src/uts/intel/io/i915n/illumos/i915_illumos.c` (blob
`1b96236486302c0df37add72dff3647023f117cb`) only returns offsets for shmem
objects with write-back mappings, plus WC/UC compatibility when the device
has LLC and the object is read/write cache coherent. It explicitly states
that GTT-aperture mappings (through fences) are not supported. Internal,
stolen and imported objects have no shmem file and no mmap offset.

LinuxKPI `lkpi_drm.c` explicitly lists the Linux DRM mmap-offset manager
(`drm_vma_*`) as unsupported. This is a separate implementation gap from
the generic GEM reservation fix. A real GTT mmap/devmap implementation must
define:
- exact mmap offset/object lifetime and file-close semantics;
- GGTT VMA/fence pinning and eviction exclusion;
- DDI `devmap` mapping and page-fault translation;
- cache attributes and CPU/GPU synchronization;
- revocation, TLB invalidation and detach/unload rollback.

No pseudocode or fake devmap implementation is substituted for these DDI
semantics.

## 6. KMS / VBT / MIPI DSI / panel

- `i915_illumos_vbt.c` (blob
  `f8a526ab81c5a37ba634f497b6e0d1dcdcdfbec9`) reads and validates VBT from
  ACPI OpRegion mailboxes/RVDA. It is read-only. No panel model, DCS packet,
  timing or power sequence is inferred here.
- `display-tus.txt` explicitly excludes the Linux DSI TUs
  `display/icl_dsi.c`, `vlv_dsi.c`, `vlv_dsi_pll.c`,
  `intel_dsi.c`, `intel_dsi_vbt.c`, `intel_dsi_dcs_backlight.c`.
  The comment identifies the missing MIPI DSI bus as the reason. The
  generated `i915_excluded.c` provides excluded-function stubs.
- No MIPI DSI host integration entry points were found in the pinned LinuxKPI
  source searches for `mipi_dsi_host_register`, `mipi_dsi_attach`,
  `mipi_dsi_device_register_full` and
  `drm_mipi_dsi_host_register`.
- The display TU set still contains real DP, HDMI, panel, PHY, PPS, atomic
  modeset, plane, vblank and backlight source files. Their presence in the
  compilation list is not proof of working DDI display attach or of this
  laptop's panel interface.
- Until a read-only VBT and owner-provided panel/transport evidence identify
  the actual interface, do not choose DSI vs eDP, do not synthesize DCS or
  power commands, and do not replace DSI stubs with guessed bodies.

## 7. Mesa / userspace compatibility

The already recorded J02 result is software-only: `softpipe`, DRI3
unavailable. It demonstrates neither Iris, Glamor, direct rendering on 46D4,
GBM/EGL device selection nor VA-API VLD. Do not treat it as GPU acceleration.
No Mesa, Xorg, libdrm or iHD rebuild is warranted by the current source
findings; first establish DRM device/runtime ABI, render node, ioctl and
symbol compatibility against the actual owner kernel.

## 8. Next code-bearing steps

1. Preserve patch 0001 as a staged upstream candidate. Await explicit Owner
   permission before writing its four upstream source paths.
2. Resolve ADL-N GGC/BDSM source and address width before writing a stolen
   memory patch. No Gen12 ID/alias/probe/attach/guard change is authorized.
3. Build a proper GEM GTT mmap/devmap patch only after the facade/DII API,
   mapping lifetime and IOMMU/TLB invalidation contracts are source-proven.
4. Keep DSI excluded until the actual panel transport is proven and a DDI
   MIPI host/bus implementation is designed and regression-tested.

**Status:** source-level gap identified; no ADL-N stolen-memory patch or
runtime qualification claimed. OFFLINE ONLY and Published HOLD remain.
