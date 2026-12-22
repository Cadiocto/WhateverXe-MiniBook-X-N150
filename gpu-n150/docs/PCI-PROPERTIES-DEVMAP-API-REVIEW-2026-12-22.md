# PCI property parsing and GGTT devmap DDI source review — 2026-12-22

Project: OI-Intel-N150
Branch baseline: `74481f065343b011244ea83d4ff86454d4f0520d`
Pinned OpenIndiana/illumos-gate: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`

This review corrects the earlier statement that matching target DDI headers/manuals were unavailable. The exact pinned sources/manuals are now read. It does not claim that a PCI property parser or a GGTT devmap implementation has been written.

## PCI properties, BARs and rnumber

Source identities:
- `sys/pci.h`: `9fbdb95160b6f85726567e4a05fe1704293b8168`
- `i86pc/io/pci/pci_common.c`: `7d8e9666b7231ddeac5be051eff1b36eb6bfe367`
- `common/io/pciex/pcieb.c`: `2857a0df768aefd64c6d5cad112b0ef1c8c0385a`
- `sys/ddi_impldefs.h`: `2570fe877226fae9692f90b8190c0c3eb3abf2c5`
- `i86pc/io/rootnex.c`: `fc11f7c1cbbc1e3968ac2814fbdcb98ce471eb5f`

Findings:
- PCI `reg` and `assigned-addresses` are five-cell tuples: phys_hi, phys_mid, phys_low, size_hi, size_low. Reject non-multiple-of-five lengths before parsing.
- `pci_common_get_reg_prop()` skips config-space and non-relocatable entries. For relocatable entries it matches `assigned-addresses` by `PCI_CONF_ADDR_MASK` (low 24 bits, BDF + register offset), and rejects zero assigned mid/low address. A defensive parser should additionally require exact BDF, address-space type, size, unique match, and no extra/unmatched assigned records.
- `pcieb` reads `reg`, counts `pci_regspec_t` tuples, and implements `DDI_CTLOPS_REGSIZE` by indexing the tuple array. `rootnex_map()` resolves `DDI_MT_RNUMBER` through `i_ddi_rnumber_to_regspec(rdip, rnumber)`. Thus rnumber is the tuple's position in `reg`, not a BAR number.
- PCI address type distinguishes config, I/O, MEM32 and MEM64. Standard BAR registers occupy 0x10..0x24; expansion ROM is at 0x30. A MEM64 BAR consumes its next BAR slot. I/O, ROM and legacy decode resources must be separate from memory BAR inventory.
- `PCI_HARDDEC_VGA` is defined as three VGA hard-decode reg entries. That count alone does not identify arbitrary nonstandard I/O tuples as VGA; class/legacy decode context must be independently supplied.
- Native non-XPV x86 `rootnex_map_regspec()` sets `pbase = rbase`; rootnex asserts that the root nexus has no ranges. This is evidence for that exact rootnex path only. It is not a generic identity mapping rule for a device behind PCI bridges. `pcieb` bridge ranges must be accounted for. The parser must require explicit translation provenance and keep PCI bus BAR address separate from CPU physical address.
- Patch 0004 still validates an already translated memory-BAR array. It does not parse either property, derive rnumber, account for 64-bit BAR pairs, or perform bus-to-CPU translation.

## devmap DDI contract

Source/manual identities:
- `sys/sunddi.h`: `08562fc5c607e478a1154516616cc389d9e4dcd1`
- `sys/ddidevmap.h`: `b0794a6bd5a6f8bec0fee76f313666e62c426f45`
- `man9e/devmap.9e`: `2299f5166bbf1187daf2cc981c432f26b97128f9`
- `man9e/devmap_map.9e`: `ab774102aed3694fd31ff6bb985aadabe37e54ec`
- `man9e/devmap_access.9e`: `b1ebe492a20aa35fe5d348ceda96e26c5784adde`
- `man9e/devmap_dup.9e`: `23b922974d9ced474f2aa09a44c1438da9b2fc26`
- `man9e/devmap_unmap.9e`: `c03cb348e073834c9ebd8470a0bcd60e48de8ada`
- `man9f/devmap_devmem_setup.9f`: `9db9fbb11c4a9ee3807a8652bbe6b213d538787d`
- `man9f/devmap_unload.9f`: `063322dad601ebbb78d5df47eac99584cec6bd1b`
- `common/vm/seg_dev.c`: `371625000ef7226afdfa6bc3e1a3b3d6ca4c2b49`

Findings:
- `devmap_devmem_setup()` is the device-memory BAR path. It takes `rnumber` and `roff`, walks the device tree to resolve the physical address, and requires the range to be physically contiguous and page aligned. `devmap_umem_setup()` is only for `ddi_umem_alloc()` kernel memory.
- Callback ABI: map/access/dup/unmap, revision `DEVMAP_OPS_REV`. The system copies the callback struct.
- map runs after physical mapping setup; it creates private per-mapping data. dup is used for fork and must create private data; failure can fail fork. unmap covers full, prefix, suffix and middle unmaps; it must create private state for each surviving piece and release the old state. unmap is void, so cleanup must not fail.
- access should call `devmap_default_access()` for a non-context-switching mapping. unload invalidates translations and makes a later access invoke access; it does not end mapping lifetime or release VMA/fence/runtime-PM leases.
- `seg_dev.c` implementation allocates an access handle with `KM_SLEEP`, creates a `DDI_MT_RNUMBER` / `DDI_MF_DEVICE_MAPPING` map request and calls `ddi_map(dip, ..., roff, len, ...)`. The manual's CONTEXT paragraph says devmem_setup may be called in interrupt context, while this implementation uses KM_SLEEP. A driver must call it only in the normal user mmap/devmap path, never from interrupt context.
- Cache flags are mutually exclusive: CACHED, UC_WR_COMBINE, UNCACHED. The right cache attribute for the actual GGTT BAR is not yet proven and must not be guessed.
- close(fd) does not end a mapping. The lease must survive fork/dup and partial munmap pieces until final unmap or a separately proven revoke. Detach/suspend/surprise-removal behavior is not solved by the callbacks themselves.
- No devmap source implementation is added in this checkpoint. The remaining code prerequisites are validated BAR/rnumber/roff, explicit translation, page-contiguous resource, proven cache policy and a tested per-piece lease lifecycle.

## Latest branch change preserved

Commit `74481f065343b011244ea83d4ff86454d4f0520d` added a `prefetchable` attribute to each memory BAR candidate and validates it is boolean. This preserves the PCI attribute in the candidate inventory; it does not yet compare it against an independently expected attribute or select a cache policy. This commit was present before this review and is preserved.

No active call site, resource acquisition, probe/attach, PTE read, framebuffer takeover, target build, module load, Actions or hardware operation was performed.
