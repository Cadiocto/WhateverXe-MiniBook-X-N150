# ADL-N AMD64 PA input and memory-BAR preflight (inactive)

Status: **source candidate only; no active caller, probe, attach, target build or hardware use**.

## PA source contract

Pinned OpenIndiana/illumos-gate commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.

- `cpuid.c` stores CPU physical-address width in `cpi_pabits` from CPUID leaf `0x80000008` when available.
- Native AMD64 PAE `hat_i86.c:mmu_init` computes `highest_pfn = mmu_btop((1ULL << pa_bits) - 1)`.
- With 4 KiB pages, the candidate computes `limit_exclusive = 1ULL << pa_bits` and `highest_pfn = (limit_exclusive - 1) >> 12`.
- Candidate input envelope is 32..52 bits from the 4 KiB PTE address field. This is a conservative input validation range, not a measurement.
- Actual CPU PA width for the owner's current boot is **UNKNOWN**. No CPUID value, symbol, private `mmu` object, 39-bit DMA mask, 48-bit PPGTT or BAR address is used as a substitute.
- `cpuid_get_addrsize` import is not added. Symbol visibility, KMOD export, ABI, context and origin have not been independently proven.
- Unknown/zero PA width is rejected before the first PCI configuration read.

## Patch 0004 candidate

Files added under `gpu-n150/memory`:
- `adln_amd64_pa.c/.h` — validates explicit PA bits and optional independent highest PFN; produces a stolen-memory candidate with checked exclusive limit and inclusive resource end.
- `adln_bar_inventory.c/.h` — checks a caller-supplied complete memory-BAR slot mask, duplicates, omissions, pairwise conflicts, the aperture BAR and framebuffer interval inputs.

The existing LinuxKPI PCI-config adapter and stolen decoder are changed to clear output structures before returning on invalid arguments. Kernel header mode selects `sys/types.h`, `sys/null.h` and `sys/stdint.h` under `_KERNEL && __illumos__`; host mode retains standard headers.

The inventory preflight accepts **already CPU-translated** memory BAR ranges. It does not parse `reg` or `assigned-addresses`, derive `rnumber`, identify I/O or ROM resources, decode 64-bit BAR pairs, prove the complete expected mask, or translate PCI bus addresses. The `expected_mask` and `aperture_slot` must be independently sourced. These missing steps are the next parser/translation stage.

The preflight does not inspect GGTT PTEs, acquire BAR resources or take over the framebuffer. A set of supplied intervals cannot prove live PTE-to-physical mapping. Display and headless `I915N_DISPLAY` paths remain unchanged.

## Independent host evidence

The independent audit at exact project HEAD `73bcdfab1d48cec352115b69a2bf9ecbf20ecc11` applied the project-side patch in a disposable copy, compiled the PA and BAR candidate with strict GCC, ran 454 checks normally and under UBSan, and reverse-applied the patch with byte-exact restoration. It also reports the prior 58/58 stolen decoder and 21/21 LinuxKPI adapter regressions, RUN012 groups 27/27, 10/10, 7/7 and 3/3, and GEM Python 9/9. These are independent host-only audit results, not target build/runtime/hardware evidence. This integration turn did not independently repeat the complete 12/138-file recheck.

## Pinned property and nexus semantics for next stage

- `pci.h` defines `pci_regspec_t` as five 32-bit cells: `pci_phys_hi/mid/low` and `pci_size_hi/low`.
- `pci.c:pci_bus_map()` obtains the `reg` array; `rnumber` indexes tuple position in `reg`, not a BAR slot.
- `pci_common_get_reg_prop()` matches relocatable `reg` entries to `assigned-addresses` by `PCI_CONF_ADDR_MASK`. The current generic implementation does not validate all duplicate/truncated/missing cases required by this candidate.
- `pci_phys_hi` encodes BDF, register offset, address-space type, prefetch and relocatable flags. The register offset is not the `rnumber`.
- `rootnex_map_regspec()` on native x86 (non-XPV) passes the bus address page base through as the physical address; the PCI bus mapping path delegates to this root nexus. This source proof is specific to the pinned native x86 rootnex path, not a generic identity assumption. The future property parser must still require the matching nexus path/translation evidence and fail closed otherwise.

## Immutable external patch target

Production patch: `gpu-n150/patches/0004-adln-amd64-pa-inventory.patch`.
Upstream base commit/tree: `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710` / `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.
It is intentionally staged only; upstream remains READ-ONLY.
