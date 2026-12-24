# RETRY-13 SOURCE-PAIR DISCOVERY AND THREE-TARGET CTF HOST QUALIFICATION

**Checkpoint UTC:** 2026-12-24T19:07:48Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Verified HEAD:** `4acdd109e836346b84648a1aaa05ce707e4bb2f2`  
**Host run:** [#23 / 51631338346](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51631338346)  
**Artifact:** `17787145429`  
**Artifact SHA-256:** `850061d0f51dcbf3bfd2b061920ad2279188e5b25732a3ca755836f96f78067c`

## Qualification result and boundary

Run #23 completed SUCCESS. It ran the no-VM host workflow in `DISCOVERY_ONLY` mode. It is a successful clean source replay with three target host argv checks and reverse proof, but not the final strict pinned-input qualification and not an OpenIndiana native build. No native guest was launched.

## Source-pair order and exact roots

Pinned DRM commit: `f65a9df3079f57a8479cd1d966bcd400e5def710`; pristine tree: `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.

A1-only patches are 0001–0007 followed by `gpu-n150/evidence/run012/adln-plan/A1-inventory.diff`. Common overlays 0008 and 0009 are applied to pristine source, in order, before A0 export. A1 inherits this common overlay tree and does not apply the two common patches again.

- A0 common-overlay tree: `0cefb013b91cc703946deb72f2cb728a4b12ad0d`.
- A0 export: 1,579 regular files; manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- Final A1 tree: `49b829033e45d0e4f57ee7e46ce5496e286ada82`.
- A1 export: 1,594 regular files; manifest SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`.
- Delta inventory: 22 changed paths.

Exact 10-tree replay sequence from the artifact:

```text
5b76c9ffaa7515e765dc6e778c56b5c35d144f21
0a64577e4177858d390e2d61b11ef7bd40f58322
465eb316a8847892cc1f0c3ce44438408d2b0600
c3b4fe26e2ce95b94808282b280cd7cc0891171e
4d7297a233e6c37b858c21b43e6f19cc5ca35bd4
bb240cae31e91f04d8466b520394fd85aa716b9b
05de4d77dd428793c7afe9a1b7f758fd90e852db
616990e90b3dba97f582dc8a593c1400e183b276
ee8cd81a8dc79747a0c4893eb556ff1a697ce125
49b829033e45d0e4f57ee7e46ce5496e286ada82
```

The replay log confirms each numbered A1 patch and the A1 inventory transition. For each transition, both common overlays are temporarily reversed to recover the exact legacy root, then reapplied and checked to restore the overlay tree. Final reverse returns from A1 to common-overlay A0, reverses both overlays, and restores pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.

## Three CTF generator / argv host controls

Pinned generator: `usr/src/tools/build/gen-flags.sh`. Targets were validated against each matching flags fragment and module Makefile, the pinned `Makefile.uts` `COMPILE.tu` contract and exact captured compiler argument vector. Each target had positive and pristine negative control; exact basename define, no naked basename, source/object paths and `-MD -MF <depfile>` sequence were checked.

| Target | Host object | Host depfile | Status |
|---|---:|---:|---|
| drm_core | 2,928 B | 151 B | PASS_NON_NATIVE |
| linuxkpi | 1,000 B | 332 B | PASS_NON_NATIVE |
| drm_helpers | 1,000 B | 333 B | PASS_NON_NATIVE |

Negative GCC control reproduced the original missing naked-basename input (rc=1) for all three. linuxkpi and drm_helpers require the pinned illumos LKPI prologue; the host smoke substitutes an empty host-only prologue stub solely while generating tiny GCC probe outputs. Original captured target argv remains intact. These results are not OpenIndiana native compile, CTF conversion, ELF/KMOD acceptance or ABI proof.

## Host tests and evidence integrity

Nine unittest invocations returned `OK`: host controls 6; A01 contracts 25; CTF target table/shim/DDI tests 5; collection 1; linker map 3; Rust trace 2; object/dep pairs 9; independent inspector 4; sealing 2. Total **57/57**. Workflow YAML parsing, Python compilation, shell syntax, exact patch hash/order verification and source-pair replay also completed successfully.

The archive has 14 files and 448,321 uncompressed bytes. Outer SHA-256 was independently computed from the downloaded ZIP and matches GitHub's artifact digest. The extracted `A0.sha256` and `A1.sha256` files were each counted and rehashed locally; both values match the receipt.

## Prior failure history

- RETRY-12 native Run 51586046407: FAILED at aggregate A0 LinuxKPI; drm_core subtarget had compiled and CTF metadata was present, but no A0 acceptance, A1, independent guest receipt, KVM post-check or final seal.
- Host Runs #14–#17: unexpected patch-series guard for 0009.
- Run #18: stale A0 tree assertion.
- Run #19: stale one-overlay call assertion.
- Run #20: stale test assertion expected generator path in old module.
- Run #21: Ubuntu host GCC could not process illumos `sys/types.h` due to absent Gate kernel headers.
- Run #22: helper flags generator had no `DDI_MAPFILE` environment value.
- Run #23: the host-only compatibility shim and exact pinned Gate DDI mapfile resolved those host blockers; discovery replay succeeded.

## Next strict qualification

The next commit promotes these exact A0/A1 trees, ten roots, 22-path delta and manifests to all contracts; prepares the RETRY-13/attempt-14 template and native trigger; converts the host job to normal `INPUTS_ONLY` mode with discovery bypass removed; and prints the exact current `stage_pair.py` SHA-256. The first strict host run yields that code digest. It is then sealed into `a01_contracts.py` and the RETRY-13 template, followed by another strict host PASS. Only then create the immutable exact-parent RETRY-13 request commit and launch one sequential native qualification.

## Safety / functional status

PCI Bus Master ownership/teardown and DDI FMA/access-check P0 remain OPEN. No physical attach/probe is permitted. DMA/IOMMU, GGTT/PPGTT, framebuffer lifetimes, IRQ, reset/recovery, ABI/private layout and detach/rollback are not qualified. RETRY-12 is the only native attempt and remains failed. Driver runtime/load, display/KMS, hardware 2D, Mesa/OpenGL hardware 3D, VA-API video decode, smooth CHUWI desktop/video, installer and physical hardware qualification are NOT TESTED.
