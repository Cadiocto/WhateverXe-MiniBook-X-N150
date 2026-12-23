# GPU-RUN012 — RETRY-10 live checkpoint: single guest active

**Timestamp UTC:** 2026-12-23T20:51:02Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Immutable request SHA:** `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`  
**Request parent / approved_head:** `6f1947169c5fc6bdd7f476680435b11427dec67e`  
**Actions run:** `51434382449`  
**Job:** `158935265936`

## Current verified state

Steps 1–8 are successful: host-side controls and contract tests, exact-parent/owner request validation, QEMU runtime installation, runner KVM preflight, and pinned source/SDK/VM input preparation. Step 9 is the one OpenIndiana guest and remains in progress. Post-VM KVM verification, independent host inspection, seal and artifact uploads are pending. No artifact has appeared yet.

GitHub's job-log endpoint currently returns BlobNotFound while the active guest step is running. Consequently this checkpoint does not claim that A0 compilation, the A0 independent acceptance gate, or A1 has passed.

The guest uses the immutable request commit `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`. This checkpoint changes only the branch journals with `[skip ci]`; it does not modify the request checkout or trigger a second guest. Preparation has already completed its exact-parent and remote-branch validation before the guest started.

## Required next evidence

The guest must emit a successful A0 source/object/depfile/linker/ELF/CTF/Rust acceptance report before its first A1 build command. After guest completion, require actual VM KVM verification and independent host inspection, then inspect artifacts and their full checksum manifests. No contract is relaxed if a gate fails.

**Runtime module load/attach:** NOT RUN. **Display/KMS/2D:** NOT TESTED. **Mesa/3D:** NOT TESTED. **VA-API:** NOT TESTED. **Physical CHUWI:** NOT TESTED.
