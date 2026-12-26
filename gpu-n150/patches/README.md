# OI-Intel-N150 production-source patch series

## TL05 · 26 December 2026 · isolated build inputs

Use the pinned stage_pair.py. The numeric filenames identify revisions across two branches. Applying all numbered files as one chain is invalid.

- Both variants start with 0008–0013, 0015 and 0017. This includes the VMA, private BO, IRQ and DMA changes, LinuxKPI ABI 5 and DRM facade 2.2.
- A0 applies 0018 on the shared tree. The exporter checks and reverses the leaf before starting A1.
- A1 applies 0001–0007, the ADL-N inventory, 0014, 0016 and 0019 on the shared tree. This preserves the reservation and owned SysMem paths. The two leaves touch the same three diverging Rust paths. Final A0 and A1 differ at exactly the 25 pinned paths.
- The separate A1 DDI checkout takes ddi-into-raw.diff followed by ddi-private-c893.diff. Verify both trees, the reverse, Cargo locks and target dep-info. No new lock changes since RETRY-19.

No approved device operations. Both variants keep the i915n attach refusal. No experimental Gate patch is part of these inputs.

## TL04 · 26 December 2026 · isolated build inputs

Both trees take 0008–0013 and 0015. A1 then takes 0001–0007, the temporary A1 inventory, 0014 and 0016. The common patch covers PCI, DRM, GGTT, GEM, request retirement, GuC and fence failure paths. Rebuild the entire LinuxKPI family including the export map. Neither build admits attach.

Only A1 uses an owned DDI handle for the SysMem path. After unchanged pinned vendoring, `ci/tl04_ddi.py` stages the DDI checkout at e82e75d4 with `ci/ddi-into-raw.diff` as a separate sibling of A1. Check the original and modified DDI trees, full manifest, lock hashes and dep-info. Patch 0016 changes the A1 copy of `.cargo/config.toml` and removes exactly four git source lines from that copy of Cargo.lock. Package names and versions are unchanged. Keep locked, offline builds. Do not patch the shared vendor or use the borrowed raw handle for binding.

The review-only Gate and TLB experiments remain outside this series. The native result of RETRY-18 only covers the previous TL03 inputs.

## TL03 · 26 December 2026 · isolated build inputs

Use the order in `ci/a01_contracts.py`. Both trees take 0008–0013. A1 then takes 0001–0007, `A1-inventory.diff` and 0014, in that order. Keep the 0013 LinuxKPI private ABI and all consumers together. The A1-only Rust patch uses checked budget reservation and commits accounting after successful insertion. Trace `drm_core/src/ffi/illumos.rs` in both Cargo depfile sets. RETRY-17 predates these patches. Device attachment remains disabled. The Gate and lifetime experiments are separate.

## Earlier status · GPU-RUN012 · 25 December 2026

The original 0001–0007 source series and A1 inventory delta remain pinned and independently tree-checked. Patch 0008 fixes the `drm_core` CTF translation-unit flag contract proven by RETRY-12 native `drm_core` compilation. Patch 0009 fixes the same common `COMPILE.tu` basename contract in LinuxKPI and drm_helpers, both of which are explicitly built in A0. Patch 0010 promotes the LinuxKPI FMA/checked-PCI-config implementation from review into the production common overlay sequence. Patch 0011 is incremental after 0010; SHA-256 `fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133`. The full qualification sequence is now A1-specific patches 0001–0007 plus `A1-inventory.diff`, followed by common overlays 0008–0011 before A0 export; `gpu-n150/ci/stage_pair.py` enforces this order and reverse proof. Patch 0010 is pinned to `illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`. Updated A0/A1 source trees and manifest hashes await the discovery replay; no new native qualification is claimed. Patch 0011 remains unaccepted until apply/reverse and host fault-injection checks complete.

- 0011 adds per-device Bus Master state, FMA-checked claim/release/readback, fail-closed wrapper quarantine, checked VGA I/O-decode updates, and i915 GT/GSC quiesce gating. Its two illumos module-retention symbols are listed in LinuxKPI private symbol dependencies.
- 0006 parses the [archived Chuwi npe properties](../docs/RUN012-CHUWI-NPE-RU.md).
- 0007 corrects bridge translation provenance and overlap checks.
- 0008 restores `BASENAME_CPPFLAG='-DKBUILD_BASENAME='` and `DEPFLAGS='-MD -MF'` in `usr/src/uts/common/io/drm/drm_core/ctf/flags.sh`. The missing basename prefix caused GCC to receive a naked `"drm_facade_ctf"` argument; missing depfile settings are also corrected at the source fragment, not injected as a build-only workaround.
- The [review-only drafts](review/README.md) are not part of this production source sequence; the review copy of 0010 is retained as historical provenance.
- Only top-level numbered patches 0001–0011 plus the exact A1 inventory diff are included; do not recurse into `patches/review/`. Patches 0008–0011 are common overlays applied before A0 export; patches 0001–0007 and A1 inventory remain the A1-specific transition sequence.
- The CTF flags patch has a host argv regression: it checks the exact `COMPILE.tu` expansion, the absence of the naked basename token, real command construction for the `.c` source, and nonempty test fixture `.o/.d` outputs. Those fake outputs exist only inside the isolated unit test; production `.d` files must be emitted by the native compiler.
- Final native acceptance still requires the OpenIndiana guest to compile `drm_facade_ctf.c`, run `ctfconvert -l drm`, produce `.SUNW_ctf`, and pass subsequent Solaris `ld` link and independent inspectors. The host regression is not native CTF qualification.

## Historical implementation notes

These are real unified diffs against the pinned `illumos-drm` production
sources. They are staged here only because the current write grant covers
`gpu-n150/**` in the Cadiocto repository. No upstream source has been changed.

## Patch 0001 — GEM reservation ownership

- Upstream repository: `isoriano1968/illumos-drm`
- Exact base commit: `f65a9df3079f57a8479cd1d966bcd400e5def710`
- Exact base tree: `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`
- `usr/src/uts/common/io/drm/drm-core/src/gem.rs` blob: `a9900014008b043fa19cebfb3797577cc1e796a9`
- `usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs` blob: `6c576847c782628b03a7696a16d4c4d5ee304aaa`
- `usr/src/uts/common/io/drm/drm-core/src/lib.rs` blob: `f4812065fdcd0046759786ee8988d3d3c21b2c8a`
- New file: `usr/src/uts/common/io/drm/drm-core/src/gem_reservation_owner.rs`

The patch binds `GemCore::create_reserved()` and `GemCore::charge_reserved()`
to the exact `GemCore` that issued the `Reservation`. Cross-device adoption
returns `EINVAL`; dropping the rejected reservation refunds the original
owner's budget. The FFI `new_backing()` caller now propagates that failure.
The pointer-identity helper is a small always-compiled module, so its Rust
unit test is included in the non-kernel host test configuration too.

All four diff paths are exact. `git apply --stat` parses the complete patch.
`git apply --check` also passed against a sparse source-context fixture assembled
from the exact hunk lines fetched from the pinned GitHub blobs and positioned
at their recorded source line numbers. This validates the patch syntax and
source hunk contexts, but it is not a full-repository apply check: a complete
upstream checkout was not materialized in this host. A full checkout check
remains a pre-merge gate. The source files were not written to upstream.

### Apply and test in an authorized upstream worktree

```sh
git checkout --detach f65a9df3079f57a8479cd1d966bcd400e5def710
git apply --check gpu-n150/patches/0001-gem-reservation-owner-guard.patch
git apply gpu-n150/patches/0001-gem-reservation-owner-guard.patch
cargo test --manifest-path usr/src/uts/common/io/drm/drm-core/Cargo.toml --no-default-features gem_reservation_owner::tests
```

The Rust command above targets the always-compiled helper module in the
host-test configuration; it is not a kernel build. It has not been run in
this session because `rustc` and `cargo` are not installed on the current
host. Separate Python host contract tests under `gpu-n150/tests/` validate
the patch structure and a small reservation-accounting reference model; they
are not a Rust build, DDI test, or runtime qualification.


## Patch 0002 — ADL-N inactive stolen-memory decoder and framebuffer guard

- Upstream repository: `isoriano1968/illumos-drm`
- Exact base commit: `f65a9df3079f57a8479cd1d966bcd400e5def710`
- New files only:
  - `usr/src/uts/intel/io/i915n/illumos/adln_stolen_memory.h`
  - `usr/src/uts/intel/io/i915n/illumos/adln_stolen_memory.c`
- The decoder uses PCI config GGC `0x50` and paired Gen11 BSM DWORDs `0xc0/0xc4`, preserving base bits above 4 GiB. It validates GMS, all-ones/read failures, alignment and checked end arithmetic. The framebuffer helper validates only supplied GGTT/physical/BAR intervals.
- Patch is inactive: no attach/probe/build/alias/Gen12 guard changes. Patch application and reverse-application were checked in a disposable new-file fixture with byte comparison.
- Host regression: 58/58 PASS (GCC C99, strict warnings), including equal FB range sizes, 4 KiB alignment, malformed geometry, complete BAR inventory identity and boundary adjacency; not a target build or hardware result.
- Source facts, the `0xff` comment/code discrepancy (the pinned Linux `else` branch computes 64 MiB), framebuffer ownership sequence and remaining DDI/resource blockers are in `gpu-n150/docs/ADLN-STOLEN-MEMORY-FRAMEBUFFER-GUARD.md`.


Patch 0002 revision: exact pinned Linux source formula now models GMS 0xff as 64 MiB. The updated framebuffer guard requires equal GGTT/physical FB sizes, 4 KiB alignment, complete BAR inventory including the GGTT aperture exactly once, well-formed half-open intervals and no stolen/BAR overlap. The updated 58/58 host regression is not a target build or PTE verification.


## Patch 0003 — ADL-N LinuxKPI PCI-config adapter (inactive)

- Depends on patch 0002; exact pinned illumos-drm base commit f65a9df3079f57a8479cd1d966bcd400e5def710, tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.
- Adds only usr/src/uts/intel/io/i915n/illumos/adln_illumos_pci_config_adapter.c and .h. No active call site, Makefile, PCI alias, probe/attach, or Gen12 policy change.
- Uses LinuxKPI pci_read_config_word() at 0x50 and pci_read_config_dword() at 0xc0/0xc4. Exact accessor errors (-ENODEV/-EINVAL) are preserved; all-ones success values remain rejected by the core decoder.
- Host mock accessor regression: 21/21 PASS. It is not a target DDI test or hardware read.
- CPU physical-address ceiling remains BLOCKED pending the matching OpenIndiana 2026.10 amd64 target physical-address source/contract. No DMA-mask substitution or guessed limit is used; zero/unknown fails closed.
- Patch validation: new-file patch --check/apply/byte-compare/reverse in a disposable fixture. This is not a full upstream worktree apply or target build.


## Patch 0004 — AMD64 PA input and memory-BAR preflight (inactive)

- Upstream target: `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`, tree `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.
- Production diff: `0004-adln-amd64-pa-inventory.patch` (8 upstream source/header paths; no caller or build wiring).
- Project mirrors: `adln_amd64_pa.c/.h`, `adln_bar_inventory.c/.h`; PA width is explicit input; zero/unknown fails before PCI reads. No DMA/PPGTT/BAR width substitution.
- Inventory accepts only memory BARs already translated into CPU physical addresses. It is not a reg/assigned-addresses parser and does not prove that the expected slot mask or translation map was sourced correctly.
- Independent audit exact-HEAD host results: candidate 454/454 normal and 454/454 UBSan; previous source regressions 58/58 and 21/21. These are audit host results, not target/runtime/physical results. This continuation did not re-run the full 12/138-source suite locally.
- The PA numeric width of the owner CPU remains UNKNOWN. No active call site, no KMOD private symbol import, no PCI alias/probe/attach/Gen12 change.


## Patch 0005 — PCI resource/ranges parsing and framebuffer preservation preflight (inactive)

- Target base remains `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`, tree `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.
- Production diff: `0005-adln-pci-resources-ranges-framebuffer-preserve.patch`.
- Adds six files only:
  - `usr/src/uts/intel/io/i915n/illumos/adln_pci_resources.c/.h`
  - `usr/src/uts/intel/io/i915n/illumos/adln_pci_ranges.c/.h`
  - `usr/src/uts/intel/io/i915n/illumos/adln_framebuffer_preserve.c/.h`
- Depends on 0002 (`adln_stolen_memory` range/decoder contract) and 0004 (`adln_memory_bar` type and prefetch-aware inventory). All includes resolve to earlier files in this staged patch series.
- PCI parser consumes five-cell `reg` / `assigned-addresses` tuples; it keeps `rnumber` distinct from BAR slot, checks BDF/type/size/translation, handles 64-bit BAR upper-slot consumption, and keeps ROM, IO, generic aliases and three hard-decode VGA tuple indices distinct. Expected masks/counts and nexus windows are independent caller inputs, not discovered/authenticated by this parser.
- PCI ranges parser consumes the child PCI address cells and explicitly provided parent address-cell count (CPU parent 2; PCI parent 3), retains address-space and prefetch attributes, composes nexus layers and rejects ambiguous/incomplete translation. Native x86 rootnex identity is available only behind an explicit caller-supplied source-path-proven flag; the function does not discover that ancestry.
- Framebuffer helper accepts a PTE-reader callback and validates a synthetic PTE sequence (present, non-local, memory type, contiguous physical pages, aperture/PA/stolen bounds). It does not implement a real GGTT PTE reader. The ownership helper unwinds six abstract holds in reverse order and rejects reusing a non-empty hold set, preventing a second acquire/prepare from losing the prior ownership mask.
- Historical pre-audit GCC C99 and UBSan results: PCI properties 83/83 each; ranges/nexus 69/69 each; framebuffer PTE/rollback model 151/151 each. These counts predate source commit 435d8b23fb03de9295b824298be43d9636cacea9 and do not qualify the final blobs. The updated suites have not been rerun (BLOCKED; no local project checkout).
- The parser/ranges/framebuffer bundle runners were corrected to resolve `gpu-n150/memory` relative to the repository root; the incoming candidate runner copies had pointed into `gpu-n150/tests/memory`.
- **Obsolete intermediate patch history:** the earlier 47,022-byte blob `db93824d6e58f5b858bd8a2c5d9a79bf898e9995` was superseded; the 48,743-byte blob `d44c9beaf3564160a6348f23d2ada5799d262369` was another superseded intermediate. **Current final patch 0005 is 49,008 bytes, blob `e13e5c5bc166d8cc3d5277a007b3b6888645711e`.** Its six production-file bodies were previously compared byte-for-byte with final project mirrors, 6/6 exact. In this follow-up, current-byte `git apply --stat`, `git apply --check`, apply, post-apply mirror byte comparison, reverse-check and reverse were **NOT EXECUTED**. Full apply against the pinned full upstream worktree remains **NOT PROVEN**. External upstream remains READ-ONLY.
- No Makefile/build wiring, active caller, probe/attach, PCI alias/ID, Gen12 policy or device-operation path was changed. Patch 0005 is staged/inactive; full production qualification remains HOLD.

### Final trust-boundary refinement — source commit bdfa87eeca8a791b8830a53b36e01ca29acbc436

The final audit pass also tightened two input edges in patch 0005:
- The PCI config identity tuple now rejects reserved, alias, prefetchable and relocation bits; these are resource tuple attributes, not valid configuration identity attributes.
- prefetchable=-1 is now accepted only when the translation provenance explicitly says ADLN_TRANSLATION_NATIVE_X86_ROOTNEX. It is rejected for ordinary RANGES provenance and is never silently treated as false.

New negative/positive host regression cases are in adln_pci_resources_test.c. Final patch 0005 is now 49,008 bytes, blob e13e5c5bc166d8cc3d5277a007b3b6888645711e. All six production-file bodies were compared to mirrors byte-for-byte, 6/6 exact. No host test or patch apply command was run after this last refinement; host regression status remains BLOCKED / NOT RUN.


## Patch 0010 — LinuxKPI DDI FMA and checked PCI configuration

- Production patch: `0010-linuxkpi-ddi-fma-checked-pci-config.patch`; SHA-256 `6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9`.
- Applies only to `usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c` at pinned illumos-drm commit `f65a9df3079f57a8479cd1d966bcd400e5def710`.
- Owned wrappers request `DDI_FM_ACCCHK_CAPABLE` during DDI attach before `pci_config_setup()`; the returned output capability mask is checked. Foreign wrappers only observe an existing capability and never initialize or finalize another driver's FMA state.
- Pinned illumos Gate contract: `ddi_fm_init()` is `void` with an in/out capability-mask argument; `ddi_fm_capable()` returns the capability mask; `ddi_fm_fini()` is attach/detach-context cleanup. `pci_config_setup()` selects `DDI_FLAGERR_ACC` from the device ACCCHK capability. Every checked config read/write tests `ddi_check_acc_handle()`, latches a sticky fault, and rejects subsequent config I/O.
- Cleanup covers config-setup failure, initialization failure, early config-read fault, ID mismatch, probe-failure release and normal detach. The FMA helper is not called from the final `put_device()` destructor context.
- Host contract tests target this production patch. The one-time discovery replay recalculates A0/A1 tree and manifest hashes after adding this common overlay; no native build or DDI runtime is claimed here.
