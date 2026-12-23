# GPU-RUN012 · A0/A1 isolated native workflow — technical review record

**Review base:** `cb8c89c5b27cfeffd60d13ab6337cc64bba2dbec`
**Branch:** `agent/oi-intel-n150-gpu`
**Status:** local proposal only · not published · no CI/native execution.

## 1. Separation from existing REPLAY

The existing `.github/workflows/oi-intel-n150-gpu.yml` and `gpu-n150/ci/request.json` are not modified by this proposal. The existing request blob remains `e7178cc6425da1f333ecab381a3562a550268ef4`.

The new workflow listens only to pushes on `agent/oi-intel-n150-gpu` that change `gpu-n150/ci/requests/run012-a01.json`. It uses the existing concurrency group `oi-intel-n150-gpu-native`, with `cancel-in-progress: false`. The request commit must be a one-parent commit whose only change is the new file; its parent must equal `approved_head`. The request path must not exist in the parent. Reruns (`run_attempt != 1`) are rejected. A separate `prepare_a01.py --validate-only` repeats all request, ancestry and three-approval checks before QEMU package installation or KVM smoke; full preparation revalidates them again. The request sender and workflow actor must be `Cadiocto`, the ref and repository must match the pinned project, and the remote branch must still point at the request commit.

No active request file is included. The template has PENDING markers and is not executable without a later owner-authored request commit.

## 2. stage_pair and complete source provenance

`stage_pair.py` in this package is byte-identical to the new expert archive:

`41cd6353512ca2e837d792637388eef979a96840ef16526c525023d0daa65c88`

The host preparation sequence is deliberate:

1. Fetch exact pinned upstream DRM and verify HEAD/tree, Cargo.lock, Linux i915 source pin and DDI pin.
2. Download pinned Rust toolchain components and build-std Cargo lock inputs.
3. Run `cargo vendor --locked --versioned-dirs ../vendor` with an isolated Cargo home; vendor output is outside the DRM checkout. Vendor build-std dependencies as pinned.
4. Confirm the full DRM checkout still has `.git` and `git status --porcelain -uall` is empty.
5. Run the exact expert `stage_pair.py` with the GPU root, full pinned DRM checkout and a new output directory.
6. Require `INPUTS_ONLY`, `native=NOT RUN`, the entire nine-tree sequence, exact manifest file counts/digests and the 19 changed paths.
7. Record source inventories and remove the host staging clone only after the pair is proven.

The expert tree proof is:

| State | Tree | Files | i915 TU headless/display |
|---|---|---:|---:|
| A0 | `5b76c9ffaa7515e765dc6e778c56b5c35d144f21` | 1579 | 158 / 292 |
| 0001–0007, before inventory diff | `616990e90b3dba97f582dc8a593c1400e183b276` | 1594 | 158 / 292 |
| A1 including inventory diff | `ee8cd81a8dc79747a0c4893eb556ff1a697ce125` | 1594 | 165 / 299 |

A1 inventory diff SHA-256 is `09794f976af0874694b0b19578a8aa37ac44582a99dac5c6aa0c5204c6ba7383`. The stage-pair script verifies all intermediate tree ids, mode/blob integrity, 14 C/H mirrors, protected paths and reverse application. It must not be modified.

## 3. KVM-only OpenIndiana VM

The workflow reuses the already pinned vmactions OpenIndiana VM action, pinned AnyVM/OpenIndiana release asset preparation, OpenIndiana 2026.10 build guest, x86_64 architecture, 4 vCPU and 8192 MiB. It does not configure GPU passthrough.

Before any QEMU package installation or KVM smoke, a no-VM request-validation step verifies the three explicit owner approvals and immutable one-shot request. Only then does the host step install the QEMU/OVMF/zstd/ACL packages used by the pinned VM action. It checks `/dev/kvm`, adjusts ACL for the current runner user if required, tests `KVM_GET_API_VERSION == 12`, and launches a tiny disposable Q35 QEMU instance with explicit `accel=kvm`. It captures QEMU version/package/binary SHA and launch stdout/stderr.

A wrapper is put first in `GITHUB_PATH`. Exact read-only AnyVM queries are allowed. Every actual VM launch must explicitly request KVM; missing accelerator, default mode, TCG, mixed accelerator or unknown forms are rejected. After vmactions, the workflow confirms that the action invoked the same binary hash and that an actual VM launch was accepted as KVM. No TCG retry/fallback exists.

Historical evidence says Run #58 failed at KVM permission and Run #63 ran TCG replay only. This proposal has not tested whether the current hosted runner grants usable KVM. A failed KVM preflight intentionally prevents VM creation and build.

## 4. One shared N4 non-DEBUG SDK

Gate pin: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`; tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. DDI map SHA-256: `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`.

A single disposable OpenIndiana guest builds Gate `bootstrap`, `setup` and UTS `install` in a private `gate/proto/root_i386`. Gate `bldenv` runs through `env -i` and explicit `+d` (non-DEBUG), so it does not inherit the driver build's GCC14 environment. Expected Gate primary compiler is GCC `10.5.0-oi-3` with GCC14 configured as shadow; the driver build uses GCC `14.3.0-oi-4`. Rust nightly, stable, rust-src, target spec, Cargo.lock and vendor are pinned independently.

The exact C/Rust input set reused by A0 and A1 comprises:

- Gate generated `usr/include` and relevant generated UTS headers, with a SHA-256 manifest;
- Gate DDI mapfile;
- provider ELF/CTF for `unix`, `genunix`, `specfs`, `gfx_private`;
- a read-only sysroot copied once from that Gate proto and supplemented only by the two pinned DRM headers.

The Gate `gfx_private` provider path is derived from the pinned `Makefile.psm` and `uts/i86pc/gfx_private/Makefile`: `platform/i86pc/kernel/misc/amd64/gfx_private`. The Gate SDK script and collector use that location.

**Important authorization boundary:** this design runs `dmake install` only for pinned Gate UTS into the private disposable proto. It does not install GPU KMOD or alter the active OpenIndiana guest root/boot environment. Nevertheless this is still an `install` target and must be explicitly authorized by the owner. The request contract now requires `private_gate_proto_authorization=GO-PRIVATE-GATE-UTS-PROTO-INSTALL`; until that value is present, the job is rejected. GPU modules use only `dmake setup` and `dmake all`.

## 5. Sequential A0 then A1

A0 and A1 are separate complete source exports and have different `ROOT`, Cargo target, packages/proto and output directories. Both point to the same immutable read-only SDK. A0 finishes before A1 starts. The module order for each pair member is:

`drm_core → linuxkpi → drm_helpers → drm_kms → i915n headless → i915n display`

No GPU module `dmake install`, package, IPS, add_drv, modload, module load/unload, probe, attach, PCI config writes, MMIO, GGTT/PTE, suspend/resume, panel/display or physical hardware access is performed.

## 6. Link maps and Rust source trace

`ld_capture.py` wraps the pinned Solaris `/usr/bin/ld`, adds only `-m`, captures stdout/map, exact argv, output path, exit code and map SHA/size. It logs failed invocations before returning their error, including zero-length failed-link output. Each successful A0 and A1 pair must provide exactly six non-empty maps: `drm_core`, `linuxkpi`, `drm_helpers`, `drm_kms`, `i915n/headless64`, `i915n/display64`.

`trace_rust_a01.py` checks Cargo dep-info and `.fingerprint` receipts, reads the actual `drm_module.a` archive, checks the `rust-link.sh` invocation, verifies the `drm_core` map references `drm_module.a`, and hashes the final `drm_core` ELF. The four source paths tracked are:

- `drm-core/src/gem.rs`
- `drm-core/src/gem_reservation_owner.rs` (A1 only)
- `drm-core/src/lib.rs`
- `drm_core/src/ffi/gem.rs`

A0 must prove the reservation-owner module was not compiled; A1 must prove it was. The ELF, archive, map and trace JSON are distinct files. Host synthetic tests cover both A0 negative and A1 positive cases; they do not prove native output.

## 7. Collection and static inspection

The guest collects exact `.o`/`.d` sets and hashes, Rust archive, Rust dep-info/fingerprint receipts, six ELF, provider ELF/CTF, generated module maps/flags, link invocation logs/maps and commands/stdout/stderr/exit codes. Collection runs in the guest exit handler even after partial failure where possible. If Gate SDK preparation fails before its manifests or provider proto exist, the collector now emits explicit `MISSING` markers instead of aborting the partial collection; a synthetic early-failure test covers this path. Host inspection rehashes the transferred source, object and depfile inventories.

The existing `adln_a1_elf.py` runs in the OI guest because it uses target `elfdump`. It validates object plans, seven ADL-N objects, all 17 expected global functions, zero unresolved ADL-N imports, zero unexpected ADL-N consumers and matching imports between A0/A1. The host checks guest exit receipts.

The host additionally inspects ELF class/machine/type, KMOD tag, entry points, direct dependencies, symbol/provider resolution, relocation classes, KFPU intervals, CTF presence and pairwise selected `drm_core` CTF layout. `abi_layout.py` compiles the GCC/Rust ABI probe against the shared SDK. Full runtime ABI remains unverified.

## 8. Public artifact authorization

GitHub API currently reports this repository is public. GitHub documentation states that workflow artifacts may be downloaded by users with repository read access; therefore outputs from this run must be treated as public. The output artifact contains KMOD ELF, object files, `drm_module.a`, maps and evidence. The request contract requires `artifact_access_authorization=GO-PUBLIC-ACTIONS-ARTIFACTS`. A different secure/encrypted storage plan is required if the owner does not accept public distribution.

## 9. Remaining non-claims

No KVM test, VM, build, ELF, hardware or driver success is claimed. This package is a workflow proposal for independent expert review. `ACCEPT` from the expert is not owner authorization to publish or run. Even after review, publication, Gate private proto preparation, artifact access and one-shot CI require explicit owner action.
