# GPU-RUN012 / Stage B — PCI Bus Master ownership and teardown defect

**Timestamp UTC:** 2026-12-23T21:10:40Z  
**Target:** OpenIndiana Hipster 2026.10 x86_64; PCI `8086:46D4`, subsystem `1E50:8039`  
**DRM source:** `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`  
**Gate source:** `illumos/illumos-gate@c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Scope:** pinned source-only control-flow review; no PCI device operation or hardware test.

## Finding 1 — failure before driver ownership can clear a pre-existing Bus Master bit

Pinned LinuxKPI:
- `usr/src/uts/common/io/linuxkpi/include/linux/pci.h`, blob `45f1d2779bf408be7e965bb56987d4f30af9bc77`: `struct pci_dev` stores MSI/MSI-X/virtfn flags and illumos-specific config/foreign/IRQ fields, but has no `is_busmaster` or equivalent ownership bit.
- `usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c`, blob `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`:
  - `pci_enable_device()` reads `PCI_COMMAND` only; memory decoding is owned by PCI nexus.
  - `pci_disable_device()` unconditionally calls `pci_clear_master()` for an attached non-foreign node.
  - `pci_clear_master()` performs a read/modify/write of `PCI_COMMAND_MASTER` if that bit is set.
- Pinned `i915_driver.c`, blob `95ff771ffc7d9b57022b2d70e24fba11ca31123b`: Gen12 support guard and the `i915_driver_create()` failure path call `pci_disable_device()` before `i915_driver_hw_probe()` reaches its only `pci_set_master()` call.
- The only i915 `pci_set_master()` call is in `i915_driver_hw_probe()`, after DMA metadata, GGTT setup and memory-region probing.
- Therefore, when firmware/previous console ownership has already left `PCI_COMMAND_MASTER` set, an early driver rejection can clear a bit the i915 driver never claimed. This is conditional on the actual config bit being set; its value on the target has not been read.

## Finding 2 — successful remove does not visibly release Bus Master

- `i915_driver_remove()` performs DRM unregister, RCU synchronization, GEM suspend/drain, display removal, IRQ uninstall, HPD work cancellation, hardware cleanup and runtime-PM release.
- It calls `i915_driver_hw_remove()`; that helper cleans performance, OpRegion and MSI, but does not call `pci_disable_device()` or `pci_clear_master()`.
- Pinned `lkpi_pci_detach()`, same `lkpi_pci.c` blob, calls the driver's `remove()`, releases devres, checks DRM detach completion and releases the PCI wrapper. It does not clear Bus Master.
- Pinned Gate `usr/src/uts/i86pc/io/pci/pci.c`, blob `c974545e798e149a14b5bf29f786f3813b4ea379`: its `pci_detach()` unregisters PCI hotplug/error/soft-state facilities and frees software state; it has no child-device PCI Command write.
- Gate `sunpci.c` blob `b1098b4fcceac3f292a8741690ebdb6776281156` has an explicit `pci_post_suspend()` path that turns off Bus Master for suspend, but that is not a DDI detach path.
- Source search in the pinned DRM tree found the i915 `pci_set_master()` use, the LinuxKPI clear implementation, and no separate i915 clear call site. No hardware detach was executed.

This means the current successful i915 probe/remove sequence has no visible symmetric Bus Master release before the LinuxKPI PCI wrapper is freed. Treat this as a P0 teardown defect until corrected and independently inspected.

## Required design correction — do not just move a write

Implement a Linux-compatible ownership state in the LinuxKPI PCI wrapper (the pinned `struct pci_dev` currently lacks one):
1. `pci_set_master()` records a driver claim even when the hardware bit was already set; command read/write errors must not be reported as a successful claim.
2. `pci_disable_device()` clears Bus Master only if this driver instance previously claimed it. An early rejection before `pci_set_master()` must be read-only and preserve a pre-existing firmware bit.
3. A successful driver remove must drain submissions, stop/retire engines, remove IRQ/work handlers and revoke all DMA-capable contexts before the claimed Bus Master bit is cleared.
4. The detach path must not release BAR mappings, DMA handles, devres or the PCI wrapper while a claimed Bus Master bit remains set. A failed config clear/readback must fail closed and keep the node/resources pinned for recovery/retry; do not silently free them.
5. Preserve unrelated PCI_COMMAND bits and never touch foreign wrappers.

The exact helper/API design must account for the existing void Linux PCI APIs and the DDI detach retry state machine. Do not silently clear the flag when a config write fails. A source change must add regression coverage before inclusion in a native request.

## Mandatory host regression matrix

| Initial PCI_COMMAND_MASTER | Driver calls set_master | Path | Expected |
|---|---:|---|---|
| 0 | no | pre-ownership rejection | no config write; remains 0 |
| 1 | no | pre-ownership rejection | no config write; remains 1 |
| 0 | yes | successful remove | claim recorded; clear verified; detach may continue |
| 1 | yes | successful remove | claim recorded; clear verified; detach may continue |
| 0/1 | yes | post-claim probe failure | clear verified before resources release |
| 0/1 | yes | config read/write failure | ownership remains pending; detach blocked; resources stay pinned |
| 0/1 | no | foreign wrapper | no writes |

Also test idempotent set/clear and preservation of IO/MEM/INTx/other command bits. Host model tests are necessary but not sufficient: inspect compiled C and actual target DDI behavior before attach.

## Current execution status

Run #10: `51434382449`; request `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; immutable `approved_head`/parent `6f1947169c5fc6bdd7f476680435b11427dec67e`; job `158935265936`. Latest poll still reports steps 1–8 SUCCESS and one OpenIndiana guest step 9 IN_PROGRESS; post-VM KVM verification, host inspection, seal and uploads pending. No new guest is started. This finding does not modify its checkout.

**No driver load/attach/probe, PCI config write, BAR/MMIO, DMA, GGTT/PPGTT or GPU submission was performed.** Display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.
