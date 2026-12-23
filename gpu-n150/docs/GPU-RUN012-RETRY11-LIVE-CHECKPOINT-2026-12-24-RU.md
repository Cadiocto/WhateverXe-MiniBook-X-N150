# GPU-RUN012 — RETRY-11 live checkpoint

**Timestamp UTC:** 2026-12-23T22:21:55Z  
**Branch:** agent/oi-intel-n150-gpu  
**Request commit:** 1af7fce33abed75dec3c77097d703f55cc31e894  
**Exact request parent / approved_head:** d00aa65bdb032510c7a954e5385b6b81a4fe97d6  
**Actions run:** 51451803844  
**Job:** 158994864997  
**Current branch HEAD at checkpoint time:** 1af7fce33abed75dec3c77097d703f55cc31e894

## Immutable request protocol

GitHub commit inspection confirms one parent (d00aa65bdb032510c7a954e5385b6b81a4fe97d6) and one changed path: gpu-n150/ci/requests/run012-a01-retry-11.json (added). Request approved_head is exactly the parent SHA. Request id RUN012-A01-OWNER-GO-RETRY-11, attempt 12.

The independent host-only source discovery workflow also ran on the same request commit (Run 51451803898) and completed SUCCESS without QEMU or OpenIndiana guest. It is a separate host-only workflow, not a second native guest.

## Current native Actions state

Last poll:
- Step 1 setup: PASS.
- Step 2 exact request commit/parent checkout: PASS.
- Step 3 one-shot evidence initialization: PASS.
- Step 4 host-side controls and contract tests: PASS.
- Step 5 three owner approvals and one-shot request validation: PASS.
- Step 6 QEMU runtime installation: PASS.
- Step 7 runner KVM preflight and fail-closed QEMU guard: PASS.
- Step 8 exact pinned inputs and complete A0/A1 source preparation: IN PROGRESS.
- Step 9 single OpenIndiana guest: PENDING.
- Step 10 actual guest KVM verification: PENDING.
- Step 11 independent ELF/CTF inspection: PENDING.
- Steps 12–14 seal and artifact upload: PENDING.
- No artifact has appeared yet.

The active job-log endpoint currently returns Azure BlobNotFound while step 8 is running. Therefore no guest build, A0 receipt, or native result is claimed in this checkpoint.

## Source and qualification pins

- Stage-pair helper SHA-256: b01c5704119f674200f8987433ec9da4aa14c22b1561d50c4612bcead5989c04.
- Final source tree: 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7.
- A0 manifest: 1,579 / 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893.
- A1 manifest: 1,594 / 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b.
- CTF flags patch 0008 remains in the source-pair replay after the A1 inventory delta; drm_facade_ctf.c, ctfconvert, .SUNW_ctf checks and KMOD link are preserved.
- Full host qualification Run 51451262366: 51/51 tests PASS; py_compile, bash syntax, tool availability, full export and reverse proof PASS.

## Required execution sequence

The single guest, when step 8 completes, must execute A0 native build → independent A0 guest inspector → PASS receipt → only then A1. No A1 pass is credited without event-order evidence and the receipt. After guest completion, require post-VM KVM proof, independent host ELF/CTF inspection, final seal, artifact outer SHA and every inner checksum.

## Safety boundary

PCI Bus Master ownership/teardown P0 remains unresolved. Physical PCI attach/probe remains prohibited. No runtime module load, display/KMS, 2D, Mesa/3D, VA-API or physical CHUWI test is claimed.
