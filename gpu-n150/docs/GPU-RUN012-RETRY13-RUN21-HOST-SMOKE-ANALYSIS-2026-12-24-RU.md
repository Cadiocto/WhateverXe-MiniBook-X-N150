# RETRY-13 host Run #21 — CTF three-target smoke analysis

**UTC:** 2026-12-24T17:05:48Z  
**Run:** [51630543714](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51630543714)  
**Commit:** `82fb2d0be272596c8b9cdaa4ebb9ee4af299c4b2`  
**Result:** FAILURE; no native guest was run.

## Passed portions

- Exact pinned DRM checkout and workflow syntax / py_compile / shell checks passed.
- Host-control tests passed.
- A01 contract tests: 25/25 PASS.
- New CTF target-table tests: 3/3 PASS.
- Remaining collection/link-map/Rust/object-dependency/independent-inspector/seal test suites passed.
- Patch-order/hash test passed for the ordered 10 inputs.
- Both common overlays were applied and A0 export completed: tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; 1,579 files; manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`. The 1,579-line manifest was extracted and its SHA-256 verified independently.
- `drm_core`: exact generator flags/argv checks and positive/negative host GCC smoke passed `PASS_NON_NATIVE`; produced host object 2,928 B / depfile 151 B; negative GCC control rc=1.

## Failure

LinuxKPI passed generator and recorded argv contract checks, then its tiny host GCC smoke failed while processing the real pinned `usr/src/uts/common/io/linuxkpi/include/lkpi/prologue.h`: Ubuntu runner does not provide illumos `sys/types.h` through the target-style `-nostdinc` include tree. The prologue pulls many illumos kernel interfaces, so manufacturing a broad faux illumos header tree would be misleading and brittle. The check is host-only, not target qualification.

## Correction

The host GCC output smoke substitutes only this illumos-specific prologue include with a minimal empty host compatibility header. The original captured target argv remains immutable in the evidence record (including the original prologue path); exact target flags, basename macro, source/object paths and depfile sequence are still validated before substitution. The report marks the smoke `PASS_NON_NATIVE` and records the shim. This is only an argument/output smoke and is not a native OpenIndiana compile, CTF conversion, or ABI claim.

The new source code file is `gpu-n150/ci/ctf_flags_validation.py`; test coverage is being extended to assert the host-only shim and unmodified recorded argv.

## Evidence boundary

Artifact `17785304422` is 74,663 B; outer SHA-256 `75060dceac356bc0e2e89792c05853a1e2d18ab2ccdc3de906a621ddd03993eb` matches GitHub. It contains A0.sha256 and logs. No A1 export, final tree pin, final reverse proof receipt, or complete CTF validation JSON exists. Run #21 is FAILURE and cannot qualify the source pair.

A0 tree/manifest values above are intermediate discovery only. They are not yet copied into `a01_contracts.py`, templates, or native request pins. RETRY-13 request/native run remain prohibited until the next complete host-only clean replay passes all three targets and both exports/reversals.
