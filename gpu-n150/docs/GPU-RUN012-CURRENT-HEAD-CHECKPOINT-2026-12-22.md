# GPU-RUN012 current-head engineering checkpoint — 2026-12-22

Repository: `Cadiocto/WhateverXe-MiniBook-X-N150`
Branch: `agent/oi-intel-n150-gpu`
Checkpoint baseline: `03836a5469ff885934d6330192b3281cc9e06355`
Pinned illumos-drm: `f65a9df3079f57a8479cd1d966bcd400e5def710`
Pinned Linux: `8d3ae59288f1e7d58d76558a6ee96d533bc5019f`

This checkpoint records only work and evidence produced for the owner order. It does not declare RUN012, target build, runtime or hardware qualification complete.

## Published changes in this continuation

1. `d7081e4577aa1b564e4d663737ea96f7c1826d6a` — `Strengthen ADL-N framebuffer interval guard`.
2. `a4eb86c8f9d48e8b8f66dfd7e524e0f2350b362d` — `Add inactive ADL-N LinuxKPI PCI-config adapter`.
3. `03836a5469ff885934d6330192b3281cc9e06355` — `Fix exact stolen-range upper adjacency regression`.

All commits are ordinary fast-forward commits in the authorized repository and branch. No external upstream repository was modified.

## ADL-N framebuffer guard

Published source:
- `gpu-n150/memory/adln_stolen_memory.c` blob `df01f00a6e66cb21c84e13045d62103c21b7a0bd`
- `gpu-n150/memory/adln_stolen_memory.h` blob `b0a505adb27fee44a1b5eb38cc4ea7d347b5c22a`
- `gpu-n150/tests/adln_stolen_memory_test.c` blob `bc41d1179c97cfa5c33c9bb9c1934e356a95046d`
- `gpu-n150/patches/0002-adln-offline-stolen-memory-framebuffer-guard.patch` blob `da9ed1e461dead01b0db15d60e3d48b38c08bf20`

The guard requires equal GGTT and physical framebuffer range sizes. Smaller and larger mismatches return `ADLN_ESIZE`. Both intervals require 4 KiB aligned start and size. Malformed end arithmetic, overflow, unknown/incomplete BAR inventory, missing or duplicated exact GGTT-aperture BAR identity, stolen/BAR overlap and containment failures are rejected. Half-open intervals that touch at a boundary do not overlap.

The final upper-adjacency regression uses stolen range `[0x40000000, 0x44000000)` and the adjacent BAR starting exactly at `0x44000000`; the lower-adjacent BAR ends exactly at `0x40000000`. This was corrected in commit 03836a5 after review of the test input.

Host test: GCC C99, `-Wall -Wextra -Werror -pedantic -O2`: **58 checks, 0 failures**.

This proves only the interval model. It does not prove that the real GGTT PTE maps the framebuffer range to the supplied physical range.

## ADL-N PCI configuration adapter

Published inactive adapter:
- `gpu-n150/memory/adln_illumos_pci_config_adapter.c` blob `03c9a76ce90e2f5395a30905e2b0ad1f0d24305a`
- `gpu-n150/memory/adln_illumos_pci_config_adapter.h` blob `931a9dce50054357d573c10dc4f61832b0991cb5`
- `gpu-n150/tests/adln_illumos_pci_config_adapter_test.c` blob `3d5f1b1a21ac0e5b4033165f71190397c95bd2fd`
- `gpu-n150/tests/fixtures/adln-lkpi/linux/pci.h` blob `b9839a2793499be595d962b5be3395d58d23e3a9`
- `gpu-n150/tests/run-adln-illumos-pci-adapter-tests.sh` blob `87e5ffb74694ebaaa60e17acb06e53b9371734ef`
- `gpu-n150/patches/0003-adln-lkpi-pci-config-adapter.patch` blob `33a57a16b216cb98c439c7df8287c0a86c3fba1c`

Source proof:
- Linux ADL-N ID classification chooses `gen11_early_ops`.
- Stolen size uses PCI configuration word GGC at `0x50`.
- Stolen base uses PCI configuration DWORDs BSM low/high at `0xc0` and `0xc4`; the low DWORD is masked with `0xfff00000`, and the upper DWORD is shifted by 32.
- These are PCI configuration accesses. MMIO GGC `0x108040` and MMIO DSMBASE `0x1080c0` are distinct and are not used in this adapter.
- The pinned Linux `gen9_stolen_size()` implementation's `else` expression has no upper bound check. For the 8-bit GMS field, `0xff` follows that expression and evaluates to 64 MiB. The candidate follows the primary implementation; this is not an assertion about an independent silicon specification.
- OpenIndiana LinuxKPI `pci_read_config_word/dword()` propagate `lkpi_cfg_read()` errors: `-ENODEV` for absent device/config handles, `-EINVAL` for invalid bounds/alignment, and zero after successful `pci_config_get16/32()`. The lower getters do not separately report a hardware-read error status. Successful all-ones values are rejected by the decoder.
- Access sequence is 16-bit `0x50`, then 32-bit `0xc0`, then 32-bit `0xc4`.

Adapter host mock test: strict GCC C99: **21 checks, 0 failures**. It checks access width/order, error propagation, all-ones sentinels, PCI identity and fail-closed address-limit handling.

The adapter remains inactive. It has no production call site, Makefile/build wiring, PCI alias, probe/attach or Gen12 change.

### Physical address ceiling blocker

The exact matching OpenIndiana Hipster 2026.10 amd64 CPU physical-address ceiling is not established by the available pinned illumos-drm source tree. The 39-bit DMA mask is not accepted as a CPU physical-address ceiling. The adapter requires an explicit exclusive ceiling; zero/unknown fails closed. It does not invent a 39-, 48- or 64-bit physical limit.

Required evidence: matching OpenIndiana 2026.10 amd64 kernel source/header or platform contract proving the maximum CPU physical address and exclusive end limit. Until then there must be no active caller.

## Boot framebuffer source re-check

The pinned source sequence was re-read:
1. `con_wanted()` validates loader framebuffer containment in BAR2 and supported RGB geometry.
2. `intel_display_driver_probe_nogem()` calls `intel_initial_plane_config()` before GEM initialization.
3. `initial_plane_vma()` reads the existing GGTT PTE, checks presence and memory type, derives the selected memory-region offset, creates a preallocated object and pins the VMA at the original GGTT location.
4. The stolen-object path reserves the explicit preallocated offset; the early stolen-memory initialization supports the BIOS-to-KMS reservation.
5. The console retains framebuffer and VMA references; for tiled framebuffer it retains fence/runtime-PM references for the console lifetime. Failure paths unwind acquired references.

This is source-level evidence only. It does not establish installed binary configuration or physical N150 behavior. No new PTE reads, takeover, attach, physical writes or Gen12 enablement were performed. ROTFB Build #12 is untouched.

## GEM reservation owner patch 0001 — Rust test boundary

Pinned source identities remain:
- `drm-core/src/lib.rs`: `f4812065fdcd0046759786ee8988d3d3c21b2c8a`
- `drm-core/src/gem.rs`: `a9900014008b043fa19cebfb3797577cc1e796a9`
- `drm_core/src/ffi/gem.rs`: `6c576847c782628b03a7696a16d4c4d5ee304aaa`

The current patch's Rust test only compares identity of two `u64` references. It is not a test of `GemCore`, `Reservation`, budget accounting or FFI execution. The Python suite is also not a Rust accounting test.

Host Rust test is not a valid boundary for these types in the pinned source:
- `lib.rs` declares `gem` under `#[cfg(not(test))]` and `#[cfg(feature = "kernel")]`; ordinary `cargo test` therefore excludes the module.
- `GemCore::new` requires a real `OwnNode`/`DevInfo` and constructs a DDI `TaskQueue`, `id_space`, `vmem` arena and kstat. There is no test constructor or host mock seam in the pinned `gem.rs`.
- `reserve()`, `charge_reserved()` and `create_reserved()` are methods of that kernel-only state.
- FFI `new_backing()` is in the kernel FFI crate and calls `charge_reserved()`.

No `rustc` or `cargo` is installed in this environment, and downloads/toolchain installation are disallowed. Therefore the required test with two real `GemCore` objects and real `Reservation` values was **not run**. The minimal valid test boundary is a DDI-backed kernel test fixture that creates two live GEM cores on valid test device nodes, exercises both transfer APIs and the FFI error path, and observes each core's actual `GemStats`. A pure Rust identity helper or Python accounting model is not a substitute. No code change was made to upstream patch 0001 in this checkpoint.

## GGTT BAR-backed devmap blocker

The pinned illumos-drm repository tree does not contain matching production OpenIndiana target headers/manual pages for the BAR-backed `devmap_devmem_setup()` contract. The similarly named headers found in-tree are small LinuxKPI host-test fixtures, not the target DDI ABI.

Still unproven: callback ABI, sleepability, exact callback error semantics, cache attributes, TLB invalidation and detach/revoke behavior. Required source: OpenIndiana Hipster 2026.10 amd64 matching `sys/ddi.h`/`sys/sunddi.h` plus the corresponding devmap(9E)/devmap_devmem_setup(9F) manuals. No `devmap_umem_setup()` substitution or fake BAR devmap was added.

Generic GEM lifecycle proof remains: closing fd does not terminate an existing mapping; VMA/fence/runtime-PM references must survive until the final mapping-piece unmap or a documented successful revoke.

## RUN012 exact-head test closure

Current immutable GitHub tree at HEAD `03836a5...` has 1,422 entries and is not truncated. The supplied handoff is not a checkout: its `sources.tsv` has 138 paths and records an older base snapshot (HEAD `94391982...`). At least the C15 checker, its test and the C15 matrix have since changed:
- current `gpu-n150/run012/c15_ffi_check.py`: `68ade3389418898dff74ed96b224f21b198b2b75`
- current `gpu-n150/run012/test_c15_ffi_check.py`: `7a205f9ec7a4f5055a52b77cfeea391fbc742bb4`
- current `gpu-n150/evidence/run012/c15-source-contract-matrix.json`: `454ffeab35f7bde6e80ddb0f0920c34cde55ca75`

These do not match the older audit manifest. The local partial source set also lacks the current full RUN012 import closure.

Completed exact-head subset:
- `replay_request`: **7/7 PASS**. The local runner `discovery12.py`, discovery manifest, test module, request parser and immutable `request.json` were checked against current GitHub blob IDs before execution. The test validates replay-request parsing only.

Not qualified:
- RUN012 27-test group: not run on the exact current closure.
- Actions 10-test group: not accepted as exact-head qualification; exact evidence inventory bytes were not restored with matching Git blob identity.
- seal diagnostics 3-test group: not run; its `seal.py` import closure reaches additional absent project modules (including `tables10`, `inspect9/10/11`, `probe12`, `desktop12`, `desk_trial11`, `replay_k10`, `witness11`, `ips11` and `sources11`).
- No stubs or reduced dependency set were used to claim these groups.
- C12 remains PASS only for the byte-exact link-output subgate; not full C12/RUN012. C07/C08 BLOCKED. C13 RELRO FAIL. Runtime ABI/private layouts UNVERIFIED. Historical attempt 6 with 26 tests remains immutable.

## Qualification boundary

| Area | Status |
|---|---|
| ADL-N guard production source | Published, inactive |
| ADL-N guard host regression | 58/58 PASS |
| LinuxKPI adapter production patch | Published, inactive |
| Adapter mock host regression | 21/21 PASS |
| Full pinned-tree application | Not established; disposable new-file fixture only |
| CPU physical-address ceiling | BLOCKED |
| Boot framebuffer preservation | Source-level only |
| BAR-backed GGTT devmap | BLOCKED on target DDI contract |
| GEM Rust accounting test | BLOCKED on DDI-backed test fixture and missing toolchain |
| RUN012 | Exact-head closure incomplete |
| Replay request group | 7/7 PASS on exact current local inputs |
| Target kernel/driver build | Not run; prohibited |
| Runtime | Not run; prohibited |
| Physical hardware test | Not run; prohibited |

## Invariants

`gpu-n150/ci/request.json` remains unchanged at blob `e7178cc6425da1f333ecab381a3562a550268ef4`. External upstream repositories remain READ-ONLY. No GPU Actions, target build, module installation/loading, BE operation, PCI alias, probe/attach, Gen12 change, firmware/DSI/panel/backlight experiment, framebuffer takeover or hardware access occurred. ROTFB Build #12 and unrelated devices/drivers remain untouched.

OFFLINE ONLY. Published HOLD. RUN013 prohibited.


## Final test-file byte check and output fix

Commit `f87382ad88c85b45ad9520c5151855910a4c035f` corrected six printf format strings in the published test file. Its final Git blob is `bc41d1179c97cfa5c33c9bb9c1934e356a95046d` and matches the exact local source that was compiled. The guard source/header and adapter source/header/test/mock-header also matched their published Git blob IDs before the final test runs. After this byte check: guard/decoder test 58/58 PASS; adapter test 21/21 PASS.
