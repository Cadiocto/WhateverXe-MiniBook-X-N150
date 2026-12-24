# RETRY-13 host gate — dual-overlay source replay and three-target CTF argv validation

**UTC checkpoint:** 2026-12-24T17:02:09Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Parent:** `b8110f2e1a0018f7f7b141c5411d2a31d99a55af`

## Source-pair order

- A1-only changes: patches 0001–0007 followed by `gpu-n150/evidence/run012/adln-plan/A1-inventory.diff`.
- Common overlays: patch 0008 then patch 0009. Both apply once to pristine pinned DRM source before A0 export. A1 inherits the A0 common-overlay tree and must not apply either common patch again.
- Reverse proof removes common patches in reverse order before checking each legacy transition root; it reapplies overlays in forward order and requires the exact prior tree. Full reverse returns A1 to common-overlay A0 and then pristine base.

## Three-target validation

`gpu-n150/ci/ctf_flags_validation.py` validates the pinned generator and flag fragments for:

| Target | Flag fragment | Translation unit/object |
|---|---|---|
| drm_core | `usr/src/uts/common/io/drm/drm_core/ctf/flags.sh` | `drm_facade_ctf.c` → `drm_facade_ctf.o` |
| linuxkpi | `usr/src/uts/common/io/linuxkpi/flags.sh` | `lkpi_cpu.c` → `obj/lkpi_cpu.o` |
| drm_helpers | `usr/src/uts/common/io/drm_helpers/flags.sh` | staged `drm_mm.c` → `obj/drm_mm.o` |

For each target it runs the real pinned `usr/src/tools/build/gen-flags.sh` against A0 and the pristine baseline, reads exact `COMPILE.c` and `COMPILE.tu` definitions from pinned `usr/src/uts/Makefile.uts`, records the argument vector via a compiler recorder, and checks the basename define, absence of the naked basename, source path, object path, and exact `-MD -MF <target>.d` sequence. A pristine negative control must retain the old naked basename and reproduce GCC's missing-input diagnostic. The small host GCC smoke is only `PASS_NON_NATIVE`, not OpenIndiana compile/CTF/KMOD acceptance.

For drm_helpers, the validator invokes pinned `usr/src/uts/common/io/drm_helpers/prepare-sources.sh`, checks that exactly its four intended files are staged with no symlinks, and checks that staged `drm_mm.c` bytes equal the pinned contributed source. It does not substitute an arbitrary one-file copy.

## Source-rule precision

Pinned `Makefile.uts` defines `COMPILE.tu` with `BASENAME_CPPFLAG` and `DEPFLAGS`. The current pinned module Makefiles/Makefile.rules include explicit `$(COMPILE)` compile recipes for the selected objects. The host gate tests the requested `COMPILE.tu` variable contract using exact pinned lines; that is not represented as a native module recipe or native output. The RETRY-12 observed compiler argv and production recipe relationship remains an audit item to reconcile against immutable native logs before claiming the source-level cause is fully closed.

## Qualification boundary

The new workflow is host-only and no-VM. It checks complete regression suites, syntax, real pinned generators, positive/negative argument controls, clean A0/A1 exports, manifests and two-overlay reverse proof. A0/final tree pins and manifest hashes remain pending until clean replay evidence exists. No RETRY-13 immutable request or native guest is created by this change.

**Safety:** PCI Bus Master ownership/teardown and DDI FMA/access checking remain P0 OPEN. Physical attach/probe remains prohibited. Graphics runtime, KMS, hardware 2D/3D, VA-API and physical CHUWI qualification are not claimed.
