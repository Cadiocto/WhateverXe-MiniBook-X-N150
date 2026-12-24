# GPU-RUN012 — RETRY-16 native A0/A1 acceptance PASS

**Report date:** 2026-12-25  
**Repository:** `Cadiocto/WhateverXe-MiniBook-X-N150`  
**Branch:** `agent/oi-intel-n150-gpu`  
**Native request commit / tested source HEAD:** `4b744524663df3d6158b2b886872a5ccf244623b`  
**Immutable request:** `RUN012-A01-OWNER-GO-RETRY-16`, attempt 17  
**Request approved parent:** `da570f7be38b7c0eda4e7544109abcbe0318524a`  
**Actions run:** [51654331012](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012) — SUCCESS, attempt 1

## Executive result and scope

The immutable RETRY-16 one-shot native pipeline completed successfully. The job reports success for request validation, input preparation, OpenIndiana guest, post-VM KVM verification, independent host inspection, evidence sealing, and both artifact uploads. The native guest returned `guest-a01-complete`, exit code `0`.

This proves **OpenIndiana native A0/A1 compile and link acceptance** for the selected pinned source pair. It does not prove a running GPU driver. The final seal explicitly records hardware `NOT PASSTHROUGH / NOT TESTED`, driver load and probe/attach `NOT AUTHORIZED / NOT RUN`, runtime ABI `UNVERIFIED`, display `NOT TESTED`, Mesa/VA-API `NOT TESTED`.

## Immutable request and run identity

- Request commit: `4b744524663df3d6158b2b886872a5ccf244623b`.
- Parent / approved HEAD: `da570f7be38b7c0eda4e7544109abcbe0318524a`.
- Changed path: only `gpu-n150/ci/requests/run012-a01-retry-16.json`.
- Request IDs: `RUN012-A01-OWNER-GO-RETRY-16`; attempt `17`; all three Owner authorization identifiers were accepted.
- Run number/id: #16 / `51654331012`; completed SUCCESS; job `native-a01`; steps 1–14 completed successfully.
- Run interval: 2026-12-24T19:37:52Z to 2026-12-24T20:21:55Z.

## A0 → independent A0 gate → A1 chronology

Guest-native timeline extracted from `timeline-a01.tsv`:

| UTC | Event | Result |
|---|---|---|
| 20:15:22 | A0 build start | started |
| 20:17:46 | A0 build complete | all commands exit 0 |
| 20:17:46 | Independent A0 guest gate | PASS |
| 20:17:48 | A1 build start | started only after A0 gate |
| 20:20:10 | A1 build complete | all commands exit 0 |
| 20:20:10–20:20:15 | ADL headless and display checks | both return code 0 |
| 20:20:23 | Static ELF dumps | completed |
| 20:20:24 | Guest A0/A1 complete | exit 0 |

`A0-independent-acceptance.json` records `result=PASS`, empty failures, and these five check groups as PASS: source export; linker argv and maps; module ELF/CTF; object/depfile inventory; Rust source-archive link trace. Six A0 link maps had exact object accounting with no duplicates, missing/extra/untracked objects or unresolved entries. The A1 build begins two seconds after the independent gate PASS.

## Native build outputs and module results

Each A0 and A1 set contains six independently inspected AMD64 kernel modules: `drm_core`, `linuxkpi`, `drm_helpers`, `drm_kms`, `headless`, `display`. All 12 inspection records passed. Checks include AMD64 ELF, KMOD metadata, NEEDED dependencies, expected module entry symbols, executable/instruction metadata, strong imports, and relocation validation. Unresolved symbols: **0 for every module**. The CTF section is present in `drm_core` for both A0 and A1; other modules correctly report no CTF section in these receipts.

| Module | A0 SHA-256 | A1 SHA-256 | A0/A1 result |
|---|---|---|---|
| drm_core | `c5c30163d26c556b265af233fa61395542632c0ba6baa8e69cefa80a327700fc` | `df7a5a9bb298b3802c7d65927f211ad519f2c068d09988ac5aa769e4cee98e36` | PASS / PASS |
| linuxkpi | `7f5ea4dbd0de8e352b0e9f58bcfea69580b8ee9b081bfcf8e24f71bab63fdddd` | `7f4fbc50dde20f3aac13ff82d367bb16d921692c0ec276224263c4db6e60e2b6` | PASS / PASS |
| drm_helpers | `b4bcd551aba40270170e4b840ee0d4d09b1b3018ee22ed2ada1dc87a9970911b` | `4d5504f47619938e57864ccb20e74e70e416b37712584b5d52f9734318114df4` | PASS / PASS |
| drm_kms | `3ca3d5ece63d40714ce9e56d862d54869e5b1700fed29478daae4578e76e8954` | `8269e07dca9393dac2d1b0464acff46358d39d52c36da4d8c96883ecbb4cbbf0` | PASS / PASS |
| headless | `772e8cb1993be8cc6faa00aa37e90be6c77d875c553195b85e5e1877acd78de4` | `f95b5dadbd09acf344466c37e26ea3e66613496d223bbf5e91f7c48861a83067` | PASS / PASS |
| display | `d02c7561dfc32cc17579f56bc2ef8bbadd5ba170cbef87e5dd3390aae4839e07` | `7080a90cea3ee3c1b1445de8a1876ac2ac07746d715a021011fda04b2ef05dc8` | PASS / PASS |

The specifically requested object counts are confirmed: A0 headless 158, A0 display 292, A1 headless 165, A1 display 299. Module dependencies in the inspection receipts:

- `drm_core`: `fs/specfs`.
- `linuxkpi`: `misc/drm_core`.
- `drm_helpers`: `misc/linuxkpi`.
- `drm_kms`: `misc/drm_core`, `misc/linuxkpi`, `misc/drm_helpers`.
- `headless`: `misc/drm_core`, `misc/linuxkpi`, `misc/drm_helpers`.
- `display`: `misc/drm_core`, `misc/linuxkpi`, `misc/drm_helpers`, `misc/drm_kms`, `misc/gfx_private`.

## Link maps, object/depfile inventories and source manifests

- Link maps/invocations: 6 per generation, 12 total. Each module map accounted for every expected object: `drm_core` 1; `linuxkpi` 41; `drm_helpers` 3; `drm_kms` 41; `headless` 158 (A0) / 165 (A1); `display` 292 (A0) / 299 (A1). No missing or unresolved object entries.
- Object/depfile inventory: A0 536 objects + 536 depfiles = 536 valid pairs; A1 550 + 550 = 550 valid pairs. No empty, missing, orphan, duplicate, invalid or symlinked entries.
- Exact source roots: A0 `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 `49b829033e45d0e4f57ee7e46ce5496e286ada82`.
- A0 manifest: 1,579 entries; SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- A1 manifest: 1,594 entries; SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`.
- Both A0/A1 manifests were extracted from the outputs ZIP, independently counted and hashed; exact pins match.

## KVM and exit codes

- KVM device `/dev/kvm`; KVM API 12; QEMU 8.2.2.
- KVM preflight and QMP KVM PASS; actual QEMU VM launch count 1; accelerator `KVM ONLY`; TCG `NOT USED`.
- Every guest build task in `steps-a01.tsv` has exit code 0, including DDI ABI/layout probe, UAPI/facade compilation, all A0/A1 setup and build commands, Rust source-archive link trace, A0 independent gate, and ADL headless/display inspection.
- `guest-a01.exit`: `guest-a01-complete / 0`; `collect-a01.exit`: `0`; final `status.json`: result PASS, acceptance PASS, prepare success, VM success, actual KVM verification success, host static inspection success, collection exit 0.

## Artifact integrity and contents

| Artifact | ID | Size | GitHub / recomputed ZIP SHA-256 | Internal checks |
|---|---:|---:|---|---:|
| Native evidence | 17798652918 | 7,894,598 B | `bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc` | 327/327 PASS |
| Native outputs | 17797773771 | 210,952,943 B | `918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0` | 2,383/2,383 PASS |

The evidence ZIP contains the independent A0 receipt, final A0/A1 inspection JSON, ELF dumps (`elfdump -c/-d/-e/-r/-s`), `nm` inventories, CTF output, link invocations/maps, object and dependency manifests, guest timeline/exit, KVM preflight/QMP/actual-VM acceleration receipt, status and seal inputs. The outputs ZIP contains the A0/A1 native module ELF outputs, object and depfile trees, source manifests, generated flags/mapfiles, link maps, Rust archives/traces, and collection metadata. Both outer digest values match GitHub's artifact metadata and were recomputed from the downloaded ZIP bytes; every internal SHA256SUMS entry passed.

## Host Run #33 — separate, non-native workflow failure

[Host Run #33 / 51654331001](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331001) is a separate host-only workflow on the same request commit. DRM pinned checkout passed; step 4, `Prepare the exact pinned Gate DDI mapfile`, failed when an unauthenticated `curl -fsSL` called:

```text
https://api.github.com/repos/illumos/illumos-gate/git/blobs/532cb24737bdb839db000d7c969592e23f6b52dd
HTTP 403 (curl exit 22)
```

The preceding `git/commits/{gate_commit}` metadata endpoint succeeded. The workflow did not capture response headers or body (the command used `-f` and only the error summary was retained); therefore the precise server reason—primary rate limit, secondary rate limit/abuse policy, or permission policy—cannot honestly be inferred. No evidence shows that the immutable Gate blob or its SHA is wrong. The expected blob is pinned to SHA `532cb24737bdb839db000d7c969592e23f6b52dd`; final mapfile content SHA-256 remains `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. Native RETRY-16 did not use this REST retrieval and passed; Run #33 does not invalidate Run #16.

**Corrective action:** replace the anonymous REST blob request with an exact Git object fetch of immutable Gate commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`; assert commit, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, path blob `532cb24737bdb839db000d7c969592e23f6b52dd`, and final mapfile SHA-256 before using it. This reads the original pinned file; no stub or substitute is permitted. A regression test must reject the API/raw fallback and require the Git object SHA and content SHA checks.

## Remaining limitations and P0 work

RETRY-16 is not runtime/hardware acceptance. Explicitly still open:

1. PCI Bus Master ownership state machine: no destructive clear of foreign/firmware MASTER; claim ownership only after checked read/write/readback; release only if driver owns MASTER; fail closed on unknown/readback/error; quarantine and retain BAR/DMA/devres/wrapper memory until safe quiescence is proven; rollback and fault-injection proof.
2. DDI FMA: initialize in the correct attach context before PCI config setup; negotiate and verify ACCCHK; use FLAGERR access handles when supported; checked config accessors for every read/write; audit direct-config bypasses; correct fini context/lifetime; fail closed and quarantine on access-handle fault.
3. Runtime ABI/private layouts, module load/unload, PCI match, attach/detach, DMA/IOMMU/VT-d, GGTT/PPGTT, GEM/BO lifetime, submission/fences/retirement, IRQ, reset/recovery and quarantine remain unqualified.
4. Display/KMS, actual internal eDP modeset, hardware 2D, Mesa/OpenGL hardware 3D, VA-API decode, compositor smoothness and hardware video playback remain NOT TESTED.
5. Installer/packages, rollback/recovery/diagnostics and real CHUWI MiniBook X N150 qualification remain NOT TESTED.

The physical attach/probe gate remains closed until PCI ownership and DDI FMA P0 defects are fixed and independently tested. KVM success proves only that the OpenIndiana guest ran with KVM; it is not GPU passthrough or hardware qualification.

## Next engineering phase

Start the PCI Bus Master + DDI FMA ownership patch as a separate reviewable source change, with model-driven/fault-injected tests for foreign MASTER preservation, claim/readback, write failure, readback mismatch, already-enabled MASTER, teardown before/after claim, map/I/O outstanding, failed release and quarantine retention. In parallel inventory every direct PCI config access and prove that only checked accessors remain in the owned device path. Then run local host tests and pinned OpenIndiana native compile/ABI inspection. Do not load/probe hardware while any related P0 remains open. Only after independent P0 acceptance proceed to safe load/attach/detach and the DMA/memory/IRQ/graphics workstreams.
