# GPU-RUN012 — RETRY-11 CTF compile failure: patch-order root cause

**Timestamp UTC:** 2026-12-24T10:09:06Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Verified branch HEAD before journal updates:** `6952f602f4a9bcc6c4a7e5463aee65a74bdadd70`  
**Native request:** RETRY-11 / attempt 12; request `1af7fce33abed75dec3c77097d703f55cc31e894`; parent/approved_head `d00aa65bdb032510c7a954e5385b6b81a4fe97d6`  
**Actions:** [Run 51451803844](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51451803844), job `158994864997`.

## Final Run #11 outcome

- Steps 1–8: PASS.
- Step 9 (one OpenIndiana guest): FAILURE at `A0-drm_core-all`.
- Guest receipt: `A0-drm_core-all 1 2026-12-23T23:13:19Z`.
- A1 build: NOT STARTED.
- Independent guest A0 acceptance: NOT RUN.
- Post-VM KVM verification and independent host inspector: SKIPPED.
- Seal result: failure. Artifacts uploaded successfully.

## Run #11 artifact integrity

- Evidence artifact ID `17716897658`, size 1,292,102 bytes; GitHub digest and local ZIP SHA-256 both `9c1cc264c9c38d6a696f1524a48e01d5cbd9c5ff4efde863867f2a367a652a57`. Inner checksum verification: PASS.
- Outputs artifact ID `17716972361`, size 28,537,446 bytes; GitHub digest and local ZIP SHA-256 both `3cbe7776eb554fe835eb7d29beff9b65b6b323aebb098e8760f4804e814fa9e7`. Inner checksum verification: PASS.
- Evidence file `GUEST-A01-STATUS.txt`: `FAIL A0-drm_core-all 1`.
- `guest-a01.exit`: `A0-drm_core-all 1`.
- `A0-drm_core-all.stdout` records the exact GCC command and naked string argument `"drm_facade_ctf"`; stderr confirms GCC treated it as an input file and failed with ENOENT.
- A0 `drm_facade_ctf.o` and `.d` were retained as non-empty failed outputs, but the object lacks the required `.SUNW_ctf` because the pipeline stopped at compile. ctfconvert was not reached successfully; independent acceptance did not run.

## Primary root cause: patch 0008 is applied too late

Pinned source `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`:
- `usr/src/tools/build/gen-flags.sh` maps module `drm_core` to `$REPO/usr/src/uts/common/io/drm/drm_core/ctf` and sources exactly `$HERE/flags.sh`.
- `usr/src/uts/Makefile.uts` defines `COMPILE.tu = $(COMPILE.c) $(BASENAME_CPPFLAG)\\"$(@F:%.o=%)\\" $(DEPFLAGS) $(@:%.o=%.d)`.
- Baseline `ctf/flags.sh` defines CFLAGS/CPPFLAGS/FACADE_CHECK_FLAGS but no `BASENAME_CPPFLAG` or `DEPFLAGS`.
- Patch 0008 adds both variables to that source fragment. This is the intended original contract fix.
- However, current `stage_pair.py` exports A0 from the pristine base tree first, then applies patches 0001–0007, then A1 inventory, and only then patch 0008. Therefore A0 never sees patch 0008. This is proven by Run #11's generated A0 `drm_core.flags.mk`: `BASENAME_CPPFLAG =` and `DEPFLAGS =`. The logged GCC argv consequently contains the bare `"drm_facade_ctf"` argument.
- This is not evidence that `gen-flags.sh` drops the variables: the generator explicitly sources the patched CTF `flags.sh` when it is present. A1 never ran, so the patched generator output still requires direct host fixture and subsequent native confirmation.

## Host-only Run #11 results retained

Run [51451803898](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51451803898) completed SUCCESS. Host artifact ID `17711294703`; size 146,934 bytes; local ZIP SHA-256 equals GitHub digest `b5d9a3654951339dd6b77b75b933e5341322b60f998fd0fa9d965c3e3725f1ea`.
Counts from individual logs: 6 host-control + 24 A0/A1 contracts + 1 partial-collection + 3 linker capture + 2 Rust trace + 9 object/dep pair + 4 independent object/dep inspector + 2 seal = **51/51 PASS**. Source replay/export/reverse proof PASS:
- Old A0: 1579 files, manifest `7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893`.
- A1: 1594 files, manifest `9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b`.
- Final tree: `292fe8aa08455f31e5641fce7ca18dc7aed7b0b7`.
- Reverse proof returned to base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.

## Corrected staging design

Patch 0008 must be applied to the source index **before A0 export**, making its CTF flags a common build prerequisite. Then:
1. Export A0 with the CTF flags fix included; update exact A0 tree and manifest pins.
2. Apply only patches 0001–0007 plus A1 inventory delta; patch 0008 is not applied a second time.
3. Prove each pre-0008 stage by temporarily reverse-applying patch 0008, comparing the original pinned tree root, then reapplying it. At final tree compare the patched tree to the existing final root.
4. Reverse the A1-specific changes, then patch 0008, and prove return to pristine base.
5. On A0 export, invoke the actual pinned `gen-flags.sh drm_core` against the exported tree. Require generated `BASENAME_CPPFLAG = -DKBUILD_BASENAME=` and `DEPFLAGS = -MD -MF`.
6. Expand the exact `COMPILE.tu` source expression through a shell/Make argv-capture regression. Require one basename macro argument, no naked `drm_facade_ctf`, and correct `-MD -MF <path>.d` sequence. Keep CTF compile, ctfconvert, `.SUNW_ctf`, and independent inspector mandatory.

Calculated A0 values for the common patch:
- A0 file count remains 1579.
- A0 tree: `572a49a1f6603b0f3b3d0505800638da48401ef6`.
- New A0 manifest SHA-256: `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`.
A1 final tree and manifest are expected to stay at their existing values, but must be re-proved by clean staging and reverse application.

## Safety and next gate

No A1, driver runtime, PCI attach/probe, MMIO, DMA, GPU submission, display/KMS, 2D, 3D, VA-API or physical CHUWI test was executed. PCI Bus Master ownership/teardown P0 remains unresolved; physical attach/probe remain prohibited.
