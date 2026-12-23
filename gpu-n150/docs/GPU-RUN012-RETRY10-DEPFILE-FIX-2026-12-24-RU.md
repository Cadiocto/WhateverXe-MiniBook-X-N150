# GPU-RUN012 — RETRY-10 compiler dependency and artifact-retention corrections

**Timestamp UTC:** 2026-12-23T20:45:59Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Branch parent before checkpoint:** `8db22633b191fbec3d89c6539f4d169067a66b55`  
**Run #9 reference:** `51420503137` / request `867f418083b807c0a9a2126585f8266f990debb1`

## Corrected source-level cause

Pinned source `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710` was read without modification.

- `usr/src/uts/Makefile.uts` (blob `8588e636879327246131561fb3e79698d4ed1a1c`) defines `COMPILE.tu` as `COMPILE.c + BASENAME_CPPFLAG + DEPFLAGS + target .d path`, while default `COMPILE` is `COMPILE.c`.
- `usr/src/uts/intel/Makefile.rules` (blob `8185fb985a5f8f0a272aa87b36a2fc4ff4e77f86`) compiles standard object recipes with `$(COMPILE)`.
- `Makefile.uts` handles top-level `all` by making recursive `flags` and `build-all` invocations. RETRY-9 put `COMPILE=$(COMPILE.tu)` and `DEPFLAGS=-MD -MF` only on the parent dmake command, so the actual recursive compile did not receive these overrides.
- `Makefile.targ` (blob `60d5dd0c05eed5bfd9f4efd30d510fafbf9a0acc`) defines the exact terminal `build-all` target. Module `setup` already generates the flags file; each compile/link recipe retains `CHECK_FLAGS` validation.

## Change made

`gpu-n150/ci/guest_a01.sh` now calls the terminal `build-all` target directly after each `setup`:

```sh
/usr/bin/dmake build-all BUILD_STATE=.build 'COMPILE=$(COMPILE.tu)' 'DEPFLAGS=-MD -MF'
```

For i915n the same flags are passed with its selected `VARIANT` and `DISPLAY`. This avoids the recursive make boundary where overrides were lost. It does not create synthetic depfiles. GCC is expected to create each real `.d` as part of the actual C compile. The existing strict `scan_tree` / inspector requirement for one-to-one nonempty object/dependency sidecars is unchanged.

## Regression and workflow changes

- `test_a01_contracts.py` now asserts the two direct `build-all` invocation sites, `BUILD_STATE=.build`, `COMPILE.tu`, `DEPFLAGS=-MD -MF`, and absence of the old `dmake all` invocation pattern.
- The same test asserts the output artifact upload uses `include-hidden-files: true` for `outputs/`, preserving the 26 previously omitted hidden Cargo fingerprint receipts.
- Workflow trigger path now explicitly includes `gpu-n150/ci/requests/run012-a01-retry-10.json`.
- `a01_contracts.py` binds retry path/ID to RETRY-10 and attempt 11.
- New template `request-templates/RUN012-A0-A1-RETRY-10.json` contains exact pins and remains an unapproved placeholder template.

## File identities after WIP edits

| File | Blob SHA |
|---|---|
| `guest_a01.sh` | `966493a65981418ace7033612cde5327828b5ba3` |
| `test_a01_contracts.py` | `5eff3f5ac6ee8a3352db44265de88d2f11b74568` |
| workflow | `0dcecce607ba1fc210b7f43c573862a124ddbe92` |
| `a01_contracts.py` | `6a6e24917b9709f6d31f3c9db19a5baaebab4c7a` |
| RETRY-10 template | `cfd1d9367e503ed5705cc2025632afa3d63c0f6f` |

## Status and next gate

Static GitHub read-back confirms the A0 → independent A0 inspector → A1 order remains intact and that RETRY-10 path/contract/template match. Host unit tests have not run here; the workflow's first step executes them and has a hard dependency before QEMU and guest steps. Exactly one immutable request-only commit will follow this checkpoint, with `approved_head` equal to its exact parent. The current template is not yet a request and has not triggered a run.

**No RETRY-10 guest has launched.** No driver load/attach, display/KMS, 2D, Mesa/3D, VA-API or physical CHUWI test has been performed.
