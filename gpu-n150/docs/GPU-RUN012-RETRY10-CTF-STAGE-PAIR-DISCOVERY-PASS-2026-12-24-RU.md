# GPU-RUN012 — CTF flags source-tree discovery PASS

**Timestamp UTC:** 2026-12-23T22:14:22Z  
**Branch:** agent/oi-intel-n150-gpu  
**Branch HEAD before this report:** 6628cc818b63a6c6ddcde318a4b794c0a5b1b59e

## Host-only discovery workflow

- Run: `51449869179`
- URL: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51449869179
- Workflow SHA: `9febd47f50845eac002baea08ae257f72e005abb`
- Job: `158988337734`
- Conclusion: **SUCCESS**
- Runtime: one Ubuntu 24.04 host job. No QEMU, OpenIndiana guest or GPU operation.

## Exact source-pair replay result

Pinned DRM source: `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`; base tree `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.

The discovery receipt `INPUTS.json` reports:
- `stage = DISCOVERY_ONLY`
- `native = NOT RUN`
- A0: 1,579 files; manifest SHA-256 `7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893`
- A1: 1,594 files; manifest SHA-256 `9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b`
- changed source path count: 20
- all prior intermediate trees matched, including A1 inventory tree `ee8cd81a8dc79747a0c4893eb556ff1a697ce125`
- final tree after patch 0008: **`292fe8aa08455f31e5641fce7ca18dc7aed7b0b7`**
- reverse application completed: `Reverse OK 5b76c9ffaa7515e765dc6e778c56b5c35d144f21`

Final patch application order is 0001–0007 → exact A1 inventory delta → patch 0008 (CTF flags source correction). Both full exports were generated, their file sets and content hashes matched pinned manifests, and the complete overlay series reversed to the pristine base.

## CTF source/argv regression

The same run executed both tests in `DrmCoreCtfFlagsTests`:
- patch touches only `usr/src/uts/common/io/drm/drm_core/ctf/flags.sh`, restores BASENAME_CPPFLAG and DEPFLAGS and leaves the CTF TU/Makefile intact — PASS;
- sources the patched fragment, constructs COMPILE.tu, captures compiler argv, rejects the naked basename token, requires the real C source, `-MD -MF` dependency target and nonempty fixture .o/.d — PASS.

Result: 2/2 tests PASS. This is a host make/argv fixture, not a native compiler or CTF/KMOD result.

## Artifact integrity

Artifact ID `17712600761`; name `oi-n150-stage-pair-discovery-9febd47f50845eac002baea08ae257f72e005abb-51449869179`; size 143,843 bytes; GitHub digest and downloaded archive SHA-256 both:
`fb63cad1fca04e5fb550831a316df6443f930b477469c2b616d6eb3bf71f7229`.

Downloaded artifact contains INPUTS.json, A0.sha256, A1.sha256, stage-pair-discovery.log and ctf-argv-test.log. The extracted manifest row counts are 1,579 and 1,594, the test log is 2/2 OK, and the discovery log includes the final tree and reverse proof.

## New immutable pins

- `FINAL_ROOT = 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7`
- `STAGE_PAIR_TREES` now contains all ten ordered trees, ending at that final root.
- `STAGE_PAIR_SHA256 = b01c5704119f674200f8987433ec9da4aa14c22b1561d50c4612bcead5989c04` for `gpu-n150/ci/stage_pair.py`.
- A1 manifest remains the exact 1,594-file digest above.
- Contract request is advanced to RETRY-11 / logical attempt 12; the new retry template has the new ID, attempt and stage-pair digest. The main native workflow trigger includes `run012-a01-retry-11.json`.

A separate no-VM workflow is now being expanded to execute the full available A0/A1 host suite before the next request is emitted. RETRY-11 has **not** been created/launched yet.

## Qualification boundary

A0 native build, independent guest A0 acceptance, A1, final ELF/CTF host inspector, KVM post-verification and seal are still pending. Run #10 remains FAILURE at A0 drm_core CTF compile; no A1 began. Physical attach/probe remains prohibited while PCI Bus Master ownership/teardown P0 is unresolved. Runtime load/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.
