# ADL-N stolen-memory decoder and framebuffer guard

Status: **inactive candidate; no probe/attach integration**.

## Pinned source facts

Linux pin: `torvalds/linux@8d3ae59288f1e7d58d76558a6ee96d533bc5019f`.

- `arch/x86/kernel/early-quirks.c` selects `gen11_early_ops`: `stolen_base=gen11_stolen_base`, `stolen_size=gen9_stolen_size`.
- `gen9_stolen_size` reads 16-bit PCI configuration `GGC` at `0x50`; GMS is bits 15:8. Values below `0xf0` mean GMS × 32 MiB; the `else` branch for every `0xf0..0xff` value means (GMS − `0xf0` + 1) × 4 MiB.
- `gen11_stolen_base` reads two 32-bit PCI configuration DWORDs: `INTEL_GEN11_BSM_DW0=0xc0` then `INTEL_GEN11_BSM_DW1=0xc4`; it masks the low DWORD with `INTEL_BSM_MASK=0xfff00000`, shifts the upper DWORD by 32 and ORs the values.
- These are PCI configuration offsets, not MMIO `GGC _MMIO(0x108040)` or `GEN6_DSMBASE _MMIO(0x1080c0)`. Do not conflate the address spaces.
- ADL-N `46D4` belongs to `INTEL_ADLN_IDS` and uses Gen12 platform data with `INTEL_REGION_STOLEN_SMEM`; the MTL LMEMBAR stolen-memory path is not the ADL-N path.

The comment documents `0xf0..0xfe`, but the pinned primary implementation's `else` branch has no `0xfe` upper bound. Since GMS is an 8-bit field, `0xff` follows the same expression and evaluates to `(0xff - 0xf0 + 1) * 4 MiB = 64 MiB`. The candidate now matches that exact source behavior; this is a code-derived interpretation of the pinned Linux implementation, not an external silicon-spec claim.

## Candidate files

- `gpu-n150/memory/adln_stolen_memory.h` — pure decoder interface and fail-closed interval types.
- `gpu-n150/memory/adln_stolen_memory.c` — GGC and paired BSM decoding, checked addition, alignment and address-limit validation, plus framebuffer/stolen/BAR interval validation.
- `gpu-n150/tests/adln_stolen_memory_test.c` and `run-adln-stolen-memory-tests.sh` — deterministic host-only regression.
- `gpu-n150/patches/0002-adln-offline-stolen-memory-framebuffer-guard.patch` — two-file inactive source patch. It adds no call site, build wiring, alias, probe, attach, or Gen12 guard change.

Host result: **58 checks, 0 failures**, GCC C99 with `-Wall -Wextra -Werror -pedantic -O2`. Regression includes >4 GiB base, high/low DWORD composition, GMS table values, zero and undocumented encoding, all-ones sentinels, each register read failure, alignment, base+size overflow, caller address limit, and FB containment / BAR overlap / unknown range failures.

Patch validation: `git apply --check`, apply, byte comparison against the candidate source files, reverse apply, and clean disposable fixture passed. The fixture contains the new-file patch targets only; it is not represented as a complete upstream checkout or kernel build.

## Open integration evidence

The old pinned `lkpi_intel_gen()` only knows Gen6–Gen9. Its `lkpi_intel_stolen()` returns before parsing unknown Gen12 devices; the prior one-DWORD Gen9 BSM reader at `0x5c` is not a valid replacement for the paired Gen11 decoder.

The OpenIndiana LinuxKPI PCI-config wrapper has 16/32-bit config reads and a 256-byte conventional config-space limit; offsets `0x50`, `0xc0`, and `0xc4` fit that interface and its aligned-read rules. Patch 0002 itself has no adapter call site; the separate patch 0003 adds only an inactive LinuxKPI adapter. The real N150 nexus/IOMMU address-domain limit and actual read behavior remain unverified. A caller must supply a proven exclusive address ceiling; zero/unknown ceiling is a hard failure. No physical ranges are invented.

## Boot framebuffer preservation

Pinned source sequence in the display path:

1. `con_wanted()` claims the loader framebuffer only for the supported Intel/BAR2 aperture and supported pixel format.
2. `intel_display_driver_probe_nogem()` reads current plane state and calls `intel_initial_plane_config()` before GEM initialization.
3. `initial_plane_vma()` reads existing GGTT PTEs, resolves the backing in stolen memory, creates a preallocated object at the existing physical offset and pins its VMA at the existing GGTT offset.
4. `_i915_gem_object_stolen_init()` reserves the preallocated stolen range; `init_stolen_smem()` initializes stolen early for BIOS-to-KMS preallocated objects.
5. `i915n_con_attach_late()` verifies the active plane, retains the framebuffer object and VMA pin, and takes fence/runtime-PM references as required.

The `I915N_DISPLAY`-guarded `i915n_headless_fb_reserve()` is the headless fallback; it returns early when display is available. The source default `display` variant defines `I915N_DISPLAY`. This is source-level evidence only, not proof of the installed binary's build options or N150 execution. The existing Gen12 guard still blocks ADL-N before qualification.

The interval test proves only supplied-range containment and overlap. It does not prove that a live GGTT PTE maps the FB virtual range to the supplied physical range. That requires an authorized read-only PTE walk and a verified resource inventory. No framebuffer takeover, display attach or physical memory write was performed. ROTFB Build #12 is unchanged.

## Register naming and address-space distinction

Pinned Linux `drivers/gpu/drm/i915/i915_reg.h` defines the MMIO register map separately:
- `GGC = _MMIO(0x108040)`, with `GMS_MASK = bits 15:8` and `GGMS_MASK = bits 7:6`.
- `GEN6_DSMBASE = _MMIO(0x1080C0)`; `GEN11_BDSM_MASK = GENMASK64(63,20)` (the Gen6 mask is only bits 31:20).

That 64-bit Gen11 BDSM mask expresses the full high-address field with 1 MiB granularity. It must not be mistaken for the read mechanism used by `arch/x86/kernel/early-quirks.c`: the early-boot path obtains GGC from PCI configuration offset `0x50` and assembles the BDSM base from PCI configuration DWORD offsets `0xc0/0xc4`. Its low DWORD uses `INTEL_BSM_MASK=0xfff00000`, then the high DWORD is shifted by 32. The candidate intentionally models that early PCI-config contract, not an MMIO read of `0x1080C0`. The `GGMS_MASK` bits are not part of the stolen-size calculation in `gen9_stolen_size`; the decoder extracts only GMS bits 15:8.


## Framebuffer interval guard strengthening

The guard now rejects unless all of the following hold:

- fb_ggtt.size equals fb_physical.size; a smaller or larger physical range returns ADLN_ESIZE.
- Both framebuffer ranges have 4 KiB aligned start and size. The pinned i915 gt/intel_gtt.h defines I915_GTT_PAGE_SIZE_4K = BIT_ULL(12) and I915_GTT_MIN_ALIGNMENT = I915_GTT_PAGE_SIZE.
- All supplied intervals have nonzero start/size and consistent, non-overflowing exclusive-end arithmetic.
- GGTT framebuffer is contained in the supplied GGTT aperture BAR; physical framebuffer is contained in stolen memory.
- BAR inventory is non-empty, every BAR interval is well-formed, the GGTT aperture is represented exactly once, and no BAR overlaps stolen memory. Boundary-adjacent half-open intervals are accepted as non-overlapping.

The updated GCC C99 regression reports 58 checks, 0 failures. It covers both size mismatch directions, misaligned physical and equal-sized framebuffer ranges, corrupt/overflowing bounds, unknown and incomplete BAR inventories, BAR overlap, and adjacency on both stolen-range boundaries. This is host-only interval validation.

## Source re-check status

The exact pinned Linux PCI-config implementation was confirmed: ADL-N is assigned gen11_early_ops; gen11_stolen_base reads PCI config DWORDs 0xc0 and 0xc4, with the low DWORD masked by 0xfff00000 and the upper DWORD shifted by 32. gen9_stolen_size reads PCI config word 0x50 and uses the source expression described above. MMIO GGC at 0x108040 and MMIO DSMBASE at 0x1080c0 are separate register definitions and are not used by this early PCI-config adapter path.

The pinned OpenIndiana LinuxKPI pci_read_config_word/dword accessors propagate lkpi_cfg_read errors. The validator returns -ENODEV for absent device/config handles and -EINVAL for out-of-range or unaligned reads; on success it uses pci_config_get16/32 and returns zero. The config getters do not separately report a hardware-read status. The decoder additionally rejects all-ones sentinel values. All three required offsets meet alignment and fit within a conventional 256-byte config space.

The CPU physical-address ceiling remains unproven: the pinned illumos-drm tree does not include matching OpenIndiana target vmparam/physical-address DDI headers or manuals. A 39-bit DMA mask is not proof of the CPU physical ceiling. The future adapter must reject an unknown (zero) ceiling and receive an explicit, independently proven exclusive physical-address limit. No implicit limit is assumed.

## Boot framebuffer source re-check

Exact pinned source sequence: con_wanted() validates loader framebuffer containment in BAR2 and its supported RGB geometry; intel_display_driver_probe_nogem() calls intel_initial_plane_config() before GEM init; initial_plane_vma() reads the existing GGTT PTE, checks presence and memory type, derives the offset into the selected memory region, creates a preallocated object and pins at the original GGTT location; _i915_gem_object_stolen_init() reserves the explicit stolen offset; init_stolen_smem() initializes stolen memory early; i915n_con_attach_late()/console takeover retain FB and VMA references, and tiled framebuffer fence/runtime-PM references for the console lifetime. This is source-level proof only, not a physical N150 qualification. It does not justify framebuffer takeover or Gen12 enablement.

The interval model cannot prove that the real GGTT PTE maps the FB virtual range to the supplied physical range. No PTE reads, framebuffer takeover, attach, physical writes, target build, or hardware tests were performed. ROTFB Build #12 remains unchanged.


## Patch 0003 — inactive LinuxKPI PCI-config adapter

The separate adapter candidate is in gpu-n150/memory/adln_illumos_pci_config_adapter.c/.h and the production-source diff is gpu-n150/patches/0003-adln-lkpi-pci-config-adapter.patch. It depends on patch 0002 for the pure decoder and adds only two new source files under usr/src/uts/intel/io/i915n/illumos. It adds no build wiring, call site, PCI alias, probe, attach, or Gen12 guard change.

It checks PCI identity 8086:46d4 and calls the exact pinned LinuxKPI accessors: pci_read_config_word for GGC@0x50, then pci_read_config_dword for BSM DW0@0xc0 and DW1@0xc4. Raw accessor errors are preserved by the adapter unchanged; pinned lkpi_cfg_read returns -ENODEV for absent device/config handles, -EINVAL for out-of-range or misaligned offsets, and zero after pci_config_get16/32. A successful all-ones value has no separate getter error status and is rejected as ADLN_EREAD by the decoder. The mock host regression checks width/order, error preservation, sentinels, wrong PCI identity and unknown/too-small address ceilings: 21 checks, 0 failures.

The required CPU physical-address ceiling is not proven by the available pinned source. The adapter therefore takes an explicit exclusive ceiling argument and fails closed on zero. The 39-bit DMA mask is not used as a physical-address limit. No built-in 39-bit, 48-bit or 64-bit assumption is made. The missing proof requires the matching OpenIndiana Hipster 2026.10 amd64 physical-address contract or target kernel source/header (including the relevant amd64 vmparam/physical-address definitions) that establishes the maximum CPU physical address.

The adapter test uses a mock linux/pci.h solely to compile the accessor boundary on the host. This fixture is not a DDI implementation and is not included in the production patch. It does not prove a real PCI config transaction on N150.
