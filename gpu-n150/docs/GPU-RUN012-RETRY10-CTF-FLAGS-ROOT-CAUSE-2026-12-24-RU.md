# GPU-RUN012 RETRY-10 — Run #10 CTF compile failure and source-level fix

**Timestamp UTC:** 2026-12-23T22:03:55Z  
**Branch:** agent/oi-intel-n150-gpu  
**Branch HEAD before this report:** 3f719a9a06e6ec7eb644b0e77400d7faadbd4953  
**Run #10:** 51434382449 — https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51434382449  
**Immutable request SHA:** 86a621e4bebf9f2cf1ef30c0c1e4249c7691e669  
**Exact request parent / approved_head:** 6f1947169c5fc6bdd7f476680435b11427dec67e  
**Job:** 158935265936

## Final execution result

Run #10 completed FAILURE. Steps 1–8 PASS (host controls, immutable request validation, QEMU setup, actual KVM preflight, and pinned source/VM input preparation). The one OpenIndiana guest step 9 failed during A0 drm_core; steps 10 (post-VM KVM verification) and 11 (independent host ELF/CTF inspection) were skipped; seal failed because the guest failed; partial evidence and outputs were uploaded successfully.

The guest failed at A0-drm_core-all. A1 did not start. No A0 independent PASS receipt was produced.

## Exact GCC evidence

The captured compiler command had the argument "drm_facade_ctf" immediately after include paths and before -MD -MF. GCC reported:

```text
gcc: warning: "drm_facade_ctf": linker input file unused because linking not done
gcc: error: "drm_facade_ctf": linker input file not found: No such file or directory
dmake: Fatal error: Command failed for target .../drm_facade_ctf.o
```

The generated drm_core.flags.mk from the guest had empty BASENAME_CPPFLAG and DEPFLAGS values. The pinned usr/src/uts/Makefile.uts defines:

```make
COMPILE.tu = $(COMPILE.c) $(BASENAME_CPPFLAG)\"$(@F:%.o=%)\" $(DEPFLAGS) $(@:%.o=%.d)
```

The pinned usr/src/uts/intel/drm_core/Makefile uses $(COMPILE) for the real drm_facade_ctf.c object recipe, then invokes ctfconvert -l drm and links that object into drm_core. The CTF source is a required object; it is not optional.

The root cause is the pinned usr/src/uts/common/io/drm/drm_core/ctf/flags.sh fragment: unlike the neighboring i915n/flags.sh and drm_kms/flags.sh, it did not define BASENAME_CPPFLAG or DEPFLAGS. Thus the generic compile macro appended a naked quoted basename. The native command did create a nonempty .d through the command-line DEPFLAGS override, but the compile failed before CTF conversion. The archived drm_facade_ctf.o is 319,800 bytes and its .d is 7,860 bytes; ELF section inspection found no .SUNW_ctf. Do not count this as CTF or KMOD acceptance.

## Artifacts and integrity

- Evidence artifact ID 17709042306, 1,291,780 bytes; outer SHA-256 87304ca947307a4d24e1f5810bbc91c2703d714a85451546d8b38998bba8b9db; inner manifest 113/113 PASS, zero missing or mismatched entries.
- Native outputs artifact ID 17709986256, 28,535,377 bytes; outer SHA-256 899ae2d4f523d9349732bb42ee47832d4d0ece25845eb03df8fb16da24388ab7; inner manifest 61/61 PASS, zero missing or mismatched entries.

## Source correction now staged in this branch

New patch gpu-n150/patches/0008-drm-core-ctf-basename-depfile-flags.patch:
- Base target blob: c05a52f383413f250062c29e0bbbc3969890c24f.
- Patched blob: 56a51160e488b0227de5f9a488d41a7a63d91870.
- Patch SHA-256: de7eeded01e0c03599ecc626b8bd714ee17ef9a52bff167804872a1340440c48.
- Adds only BASENAME_CPPFLAG='-DKBUILD_BASENAME=' and DEPFLAGS='-MD -MF' to the existing CTF flags fragment. It does not modify the CTF TU, target recipe, converter or link command.

A local isolated regression fixture passed:
- exact patch apply/check and expected patched blob;
- sourcing the patched flags fragment yields the correct two variables;
- COMPILE.tu expands to one GCC argv token -DKBUILD_BASENAME="drm_facade_ctf";
- no naked "drm_facade_ctf" argv token;
- real drm_facade_ctf.c source argument and -MD -MF drm_facade_ctf.d;
- the isolated fake compiler emits nonempty test .o/.d files.
Result: PASS. This is a host command-expansion regression, not a real compiler, CTF or OpenIndiana build.

## Reproducible source staging

The stage-pair source contract now orders:
1. original production patches 0001–0007;
2. the reviewed A1 inventory delta;
3. patch 0008 as the final source overlay.

It pins patch 0008's SHA-256, preserves all pre-existing intermediate tree assertions, expects 20 changed source paths, and updates the A1 full-export manifest to 1,594 files / SHA-256 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b. The final tree SHA is intentionally still pending exact source replay. A separate Ubuntu host-only discovery workflow will perform the full apply/export/reverse proof and report that final tree; it will not start QEMU or an OpenIndiana guest. Normal qualification remains fail-closed while FINAL_ROOT is pending.

## Next gate

1. Run the host-only CTF argv regression and exact source-pair replay in the discovery workflow; require all eight upstream overlays, full A0/A1 exports, exact manifest matches and reverse application.
2. Pin the discovered final tree SHA in stage_pair.py, a01_contracts.py and regression tests; recompute STAGE_PAIR_SHA256.
3. Run all available host controls and syntax checks. Then create a new immutable RETRY-11 request (logical attempt 12) with exact-parent approved_head, add its path to the workflow trigger and launch exactly one Actions run.
4. Require A0 native C compilation, nonempty real .o/.d, successful ctfconvert, .SUNW_ctf, Solaris link maps and full independent A0 receipt before the first A1 build command.

## Safety and product state

The PCI Bus Master ownership/teardown P0 remains unresolved; physical attach/probe is still prohibited until its ownership state machine, verified cleanup and fail-closed detach recovery are implemented and tested. No physical CHUWI operation occurred in Run #10. Driver runtime/load/attach, display/KMS, 2D, Mesa/3D, VA-API and physical qualification remain NOT RUN / NOT TESTED.
