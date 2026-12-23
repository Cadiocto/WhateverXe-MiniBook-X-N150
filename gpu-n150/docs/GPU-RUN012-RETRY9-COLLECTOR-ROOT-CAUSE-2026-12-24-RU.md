# GPU-RUN012 — Run #9 final outcome and collector root cause

**Timestamp UTC:** 2026-12-23T20:44:22Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Branch parent before checkpoint:** `bfd61fc7e31f3b98c0d2f2d4c1b69c07c113d04d`  
**Run:** `51420503137`  
**Request SHA:** `867f418083b807c0a9a2126585f8266f990debb1`  
**Job:** `158887571367`

## Final job result

The run completed with job conclusion **failure**. Steps 1–8 passed. Step 9 (one OpenIndiana guest) failed at evidence collection. Post-VM KVM verification and independent host inspection were skipped.

The guest's own exit receipt is:
`guest-a01-complete 0 2026-12-23T20:33:55Z`.
The guest completed its scripted A0/A1 work with rc=0. The host-side collection returned 1: `collect_a01.py` raised `RuntimeError` because both object/dependency inventories failed. The sealed result correctly says FAIL_OR_INCOMPLETE / acceptance NOT RUN.

## What did build

- A0 manifest PASS, Rust archive/link trace PASS, A0-build-complete at 20:29:57Z.
- A1 manifest PASS, Rust archive/link trace PASS, A1-build-complete at 20:33:45Z.
- Six module link maps for A0 and six for A1 reported PASS.
- Static ADLN source inventory checks completed.
- None of those build-phase results replaces the skipped KVM verification or independent A0/A1 final inspection.

## Exact collector failure

A0: 536 objects, 491 depfiles, 491 exact pairs; 45 objects have no depfile.  
A1: 550 objects, 505 depfiles, 505 exact pairs; the same 45 objects have no depfile.  
Both sets: zero orphan depfiles, no duplicate/symlink/empty objects reported.

The absent sidecars correspond to 41 linuxkpi objects, 3 drm_helpers objects and 1 drm_core CTF object.

Read-only source review of pinned `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710` identifies the mechanism:
- `usr/src/uts/Makefile.uts` defines `COMPILE.tu` to append `DEPFLAGS` and the target `.d` path.
- Shared `usr/src/uts/intel/Makefile.rules` recipes invoke `$(COMPILE)`.
- The common `all` target invokes recursive `$(MAKE)` for flag preparation and `build-all`. The explicit command-line `COMPILE=$(COMPILE.tu)` / `DEPFLAGS=-MD -MF` from RETRY-9 did not reach that child, so it compiled with the default `COMPILE.c` lacking dependency emission.
- `drm_kms` and `i915n` define `COMPILE = $(COMPILE.tu)` in their module makefiles, which matches their complete object/depfile coverage.

Correction is to call the final `build-all` target directly after the already-executed module `setup`, with `BUILD_STATE=.build`, `COMPILE=$(COMPILE.tu)` and `DEPFLAGS=-MD -MF`. This avoids the nested make boundary and retains generated flag file validation via `CHECK_FLAGS`. The strict object/depfile checker stays unchanged.

## Artifact integrity

- Evidence artifact ID `17704726394`, 7,602,793 bytes. Outer SHA-256 matched GitHub digest `6a9df10d6a292261a61b51f4be3b4a7b72183912bc37bb714669bd202eba6ea8`. Inner checksum list: 288/288 PASS.
- Outputs artifact ID `17704935905`, 208,457,468 bytes. Outer SHA-256 matched GitHub digest `d7307ca5a3c84b3fc686119fb516e15d6f6aba7eae5a798da8b1027a51cdcec1`. Its manifest lists 2,293 files; 2,267 were present and matched, 26 hidden Cargo `.fingerprint/*.json` receipts were omitted by the output upload action, and zero present files had a checksum mismatch. The output upload must set `include-hidden-files: true`.

## Next implementation checkpoint

1. Change shared module and i915n invocations from recursive `dmake all` to direct `dmake build-all BUILD_STATE=.build` with explicit `COMPILE.tu` / `DEPFLAGS`.
2. Add regressions proving the actual target and flags; preserve strict .o/.d checks.
3. Enable hidden-file inclusion in outputs artifact and test that exact upload step.
4. Add RETRY-10 workflow trigger, request contract and template. Use attempt 11.
5. Run exactly one fresh request after tests; `approved_head` must be its exact parent. No new guest is started before Run #9 completion (now confirmed).

## Qualification

A0/A1 compile/link phase: **completed but not accepted**. Driver runtime/load/attach: **not run**. Display/KMS, 2D, Mesa/3D, VA-API, compositor and playback: **not tested**. Physical CHUWI: **not tested**.
