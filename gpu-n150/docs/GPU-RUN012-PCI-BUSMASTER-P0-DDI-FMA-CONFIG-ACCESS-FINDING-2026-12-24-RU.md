# GPU-RUN012 — PCI Bus Master P0: DDI FMA is not initialized for owned LinuxKPI PCI config handles

Timestamp UTC: 2026-12-24T13:06:31Z
Branch: agent/oi-intel-n150-gpu
Branch HEAD before this report: 82155d8070f04f0bfd3210232761339b3008a8d0
Native request/run remains immutable: request commit 0ec7d719207215150e549aefee73d0db1f6fe7d6; Run 51586046407 is in progress at guest build step 9. This report is read-only analysis and does not change the native request checkout.

## 1. Confirmed source pins

- DRM/LinuxKPI source: isoriano1968/illumos-drm @ f65a9df3079f57a8479cd1d966bcd400e5def710.
- OpenIndiana Gate: illumos/illumos-gate @ c893fd03ad8b8be59f62b9f3a1573835ff5b1b67.
- Current LinuxKPI PCI source blob: lkpi_pci.c = 4db7e88cb24f92705c2c4cf1809e7347c1b350c4.
- Current i915 driver source blob: i915_driver.c = 95ff771ffc7d9b57022b2d70e24fba11ca31123b.
- Gate ddifm.c blob = dc39ba49ab6e49ebd43b116f3d7e929f322a94e2.
- Gate i86pc PCI nexus source blob = c974545e798e149a14b5bf29f786f3813b4ea379.

## 2. New confirmed defect: access fault checking is not negotiated for the GPU dip

On the pinned Gate source, usr/src/uts/common/os/sunpci.c pci_config_setup() selects DDI_FLAGERR_ACC only if DDI_FM_ACC_ERR_CAP(ddi_fm_capable(dip)) is true. Otherwise it maps the config handle with default access attributes.

On the same pinned Gate, usr/src/uts/common/os/ddifm.c ddi_fm_capable(dip) reads DEVI(dip)->devi_fmhdl and returns DDI_FM_NOT_CAPABLE when the dip has no FMA handle. It does not inherit the parent nexus's capability implicitly.

The current upstream LinuxKPI lkpi_pci_new() creates the owned device's PCI config handle by calling pci_config_setup(dip, &pdev->lkpi_cfg). The function does not call ddi_fm_init(dip, ...). Therefore the new device dip has no FMA handle at the time pci_config_setup() decides access attributes. The resulting config handle can be non-FLAGERR even though the i86pc PCI/root nexuses support ACCCHK.

Consequently, a future implementation that merely adds ddi_check_acc_handle() after pci_config_get16()/pci_config_put16() is insufficient. Without a FLAGERR access handle negotiated on the actual device dip, DDI does not promise to surface config access faults through that check. The checked Bus Master algorithm must first establish and verify the FMA contract.

## 3. Pinned DDI evidence

Gate usr/src/uts/common/os/sunpci.c pci_config_setup():

```c
if (DDI_FM_ACC_ERR_CAP(ddi_fm_capable(dip))) {
    attr.devacc_attr_version = DDI_DEVICE_ATTR_V1;
    attr.devacc_attr_access = DDI_FLAGERR_ACC;
}
```

Gate usr/src/uts/common/os/ddifm.c ddi_fm_capable():

```c
int
ddi_fm_capable(dev_info_t *dip)
{
    struct i_ddi_fmhdl *fmhdl = DEVI(dip)->devi_fmhdl;
    if (fmhdl == NULL)
        return (DDI_FM_NOT_CAPABLE);
    return (fmhdl->fh_cap);
}
```

Gate usr/src/uts/common/os/ddifm.c ddi_fm_init(): it must be called from the driver's attach entry point, negotiates requested capabilities with the immediate parent via i_ndi_busop_fm_init(), creates the FMA handle/access-error cache, writes actual capabilities back through the fmcap pointer and stores the interrupt block cookie through ibcp. It returns NOT_CAPABLE on setup/kstat failure. ddi_fm_fini() is the matching cleanup and is only valid from attach/detach context.

Gate usr/src/uts/i86pc/io/pci/pci.c requests DDI_FM_ACCCHK_CAPABLE in its own fmcap and calls ddi_fm_init() during attach. The root nexus also advertises ACCCHK. This confirms parent-side support exists in the pinned target but does not create an FMA handle for the child device automatically.

## 4. Required P0 implementation contract (not yet implemented)

1. Owned LinuxKPI PCI wrappers only: during DDI_ATTACH, before pci_config_setup(), verify that the immediate parent reports DDI_FM_ACCCHK_CAPABLE; call ddi_fm_init(dip, &fmcap, &ibc) requesting ACCCHK; verify returned fmcap and ddi_fm_capable(dip) both contain ACCCHK. If the capability is not actually available, fail closed before any PCI_COMMAND_MASTER write.
2. Record whether FMA was successfully initialized in per-instance LinuxKPI state. Foreign wrappers must not initialize or finalize FMA state for a device owned by another driver.
3. Once the config handle is created with FLAGERR, check it after every PCI config read and write used by the Bus Master state machine. Any read/write/access-check error transitions the instance to UNKNOWN or RELEASE_PENDING. Do not retry and silently accept a value; do not clear the FMA fault and continue as if the operation succeeded.
4. On any failure after FMA init, tear down a successfully created config handle and call ddi_fm_fini() exactly once in DDI_ATTACH context. During successful detach, stop bus mastering first, tear down config handle, then call ddi_fm_fini() in DDI_DETACH context before the wrapper's final release. Ensure the state tracks whether ddi_fm_init() actually created an FMA handle, so ddi_fm_fini() is never called after a kstat/init failure that left no handle.
5. Bus Master ownership state is explicit and per pdev: UNCLAIMED, CLAIM_IN_PROGRESS/UNKNOWN, CLAIMED, RELEASE_PENDING, and QUARANTINED are minimum concepts. If PCI_COMMAND_MASTER is already set before the driver's claim, do not claim it and do not clear it as if it were owned by this driver.
6. Acquire: serialize; read PCI_COMMAND and check access handle; require MASTER clear; set only MASTER while preserving all unrelated bits; verify write access; read back; check access; require MASTER set; only then set CLAIMED. Any uncertain transaction means UNKNOWN and resources remain pinned.
7. Release: stop all GPU work first; ensure all GTs are quiesced/idle and runtime-PM state is safe; read command and check; clear only MASTER; verify write and read back; require MASTER clear before marking UNCLAIMED. Failure/mismatch remains RELEASE_PENDING/UNKNOWN and must stop teardown.
8. Generic LinuxKPI attach failure and detach must not call lkpi_devres_release_all(), unmap BARs, tear down config handle or put the wrapper unless state is proven UNCLAIMED (or the driver never owned MASTER and the pre-existing bit was never touched). Unknown state must quarantine and pin resources.
9. Checked helpers returning status are required for i915; the Linux-compatible void pci_set_master()/pci_clear_master() API alone cannot allow the driver to abort safely on failure. Only the illumos-specific helper may return the checked result to i915.

## 5. i915 ordering points verified on the pinned source

i915_driver_hw_probe() calls pci_set_master() only after GGTT enable. Subsequent fallible setup proceeds through MSI, OpRegion, PCode and DRAM detection; the error path reaches err_opregion and then frees memory regions/GGTT objects. The checked release must be inserted in that unwind before memory-region/GGTT releases, and a failed clear must bypass cleanup and quarantine.

i915 removal today calls i915_driver_unregister(), i915_gem_suspend(), unregisters GVT/display/IRQ/HPD, then i915_gem_driver_remove(), and only later i915_driver_hw_remove(). The latter removes perf, OpRegion and MSI but does not clear PCI Bus Master.

i915_gem_driver_remove() calls i915_gem_suspend_late() and then intel_gt_driver_remove() for each GT. intel_gt_driver_remove() calls __intel_gt_disable(), which wedges the GT and runs suspend_prepare/suspend_late before asserting runtime PM is asleep; it then releases migration, UC and engine resources. This suggests the teardown must be split into two phases: quiesce ALL GTs first, checked Bus Master release/readback second, then free engine/GEM/DMA resources. Do not clear MASTER before outstanding requests/DMA are stopped, and do not free them if clear is uncertain.

The i915 remove callback is void. Therefore failed Bus Master release cannot be represented as a simple error return to the DDI framework. A safe implementation must explicitly signal a quarantined/incomplete removal state to LinuxKPI, stop further freeing before DMA buffers/devres are released, make DDI detach fail, and retain the module text and all memory needed to prevent DMA use-after-free. Retrying remove must not repeat non-idempotent cleanup; a permanent quarantine/reboot-only recovery may be necessary if access remains unknown.

## 6. Required regression tests

- Parent lacks ACCCHK: FMA request fails closed; no config write, no MASTER claim.
- Child FMA handle successfully negotiated: config handle is FLAGERR and access-check result is observed.
- FMA initialization/setup failure: no invalid ddi_fm_fini call; no config access; no resource leak.
- FMA finalize exactly once on ID mismatch, config setup failure, probe failure before claim, normal detach and detach failure/quarantine paths.
- Pre-existing MASTER=1: early Gen12 rejection causes no command write and never claims ownership.
- Initial MASTER=0: successful claim/readback; successful release/readback; preserve all non-MASTER bits.
- Config read, write, access check or readback fault: state UNKNOWN/RELEASE_PENDING; no devres release, BAR unmap, config teardown or final wrapper put.
- Probe failure before/after claim; disable called before claim; release idempotence; foreign wrapper writes prohibited.
- All GTs quiesced before release; release failure stops memory cleanup; successful remove release precedes GEM/DMA frees.
- Detach retry/quarantine does not invoke remove twice or release pinned resources.

## 7. Current safety disposition

This is a source-level defect confirmed from pinned code, not a CHUWI hardware observation. No PCI config register was read or written on physical hardware. Physical attach/probe remains prohibited. No patch has been applied yet; RETRY-12 immutable native run is still in progress and its source checkout remains untouched.

**Next:** finish RETRY-12 native A0/A1 result first. Then implement the DDI FMA initialization/checking and Bus Master ownership/quarantine state machine together, with fault-injection tests and a full host qualification before any physical attempt.


---

## Follow-up audit — config-access bypasses and FMA teardown context — 2026-12-24T13:13:31Z

Additional exact source-path findings, still read-only:

1. `lkpi_pci_new()` performs direct `pci_config_get8()` for header type and direct `pci_config_get32()` for extended-config-space detection immediately after `pci_config_setup()`. These two reads bypass `lkpi_cfg_read()` and must be converted to the checked path (or followed by an access-handle check with failure abort) once FLAGERR has been negotiated. It is not sufficient to add FMA checking only inside `pci_read_config_*()`.
2. `lkpi_cfg_read()` and `lkpi_cfg_write()` are the central normal PCI config accessors. For owned wrappers, they are the natural enforcement point for a latched config-access fault and post-operation `ddi_check_acc_handle()`. Foreign wrappers are read-only except the explicitly logged host-bridge MCHBAR/DEVEN path; they cannot be given a new FMA handle by calling `ddi_fm_init()` during another driver's already-completed attach. Their existing dip capability must be observed separately; they must never participate in Bus Master ownership.
3. `lkpi_pci_free()` is the last-reference destructor and may be reached from whichever context calls the final `put_device()`. `ddi_fm_fini()` is documented for DDI_ATTACH/DDI_DETACH context only, so FMA teardown must not be hidden in that destructor. Normal successful detach must close the config handle and call FMA fini in `lkpi_pci_release()` before its final `put_device()`. Each early attach failure after successful FMA init must have an explicit attach-context unwind. Config setup failure must not leak the FMA handle.
4. The current ID-table mismatch path in `lkpi_pci_attach()` calls `put_device()` directly before the PCI wrapper is listed. If FMA init is moved before config setup, this path needs explicit attach-context FMA cleanup before the last put; don't rely on the destructor.
5. The remove path's existing `lp_removed` flag makes driver `remove()` one-shot. If checked Master release fails after the driver has quiesced, a later DDI detach retry must not call `remove()` a second time. The state machine needs an explicit permanent quarantine/incomplete-remove state or a proven resumable cleanup protocol. It must keep the node and driver text pinned and must not run `lkpi_devres_release_all()`, unmap BARs, tear down config/FMA, or drop the attach reference while Bus Master is UNKNOWN/RELEASE_PENDING.
6. On probe failure, quarantine handling must keep a stable reference to the DDI node/wrapper if the attach path returns failure; merely returning DDI_FAILURE while dropping the only attach reference is not safe for a failed MASTER clear. This needs a dedicated lifetime proof and tests, not an informal assumption about `put_device()`.

The P0 remains OPEN. No source patch or hardware access was performed by this follow-up.
