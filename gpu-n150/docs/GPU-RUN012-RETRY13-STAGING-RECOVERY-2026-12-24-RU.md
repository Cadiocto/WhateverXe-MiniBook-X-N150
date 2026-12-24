# GPU-RUN012 — RETRY-13 dual-overlay staging recovery

**Checkpoint UTC:** 2026-12-24T16:46:36Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Remote HEAD before this checkpoint commit:** `d40cca313e552aaf574fc55187f9c5350754a7fd`  
**Handoff snapshot:** `ba5167bdbf54f7f8ddb88d5dbb360ee7568c14a5`

## Verified ancestry

The current branch is four first-parent commits ahead of the handoff snapshot and zero commits behind it:

1. `e365d9f2e2522ba0ed664de63dda9af5802e21b9` — promote native LinuxKPI CTF failure / patch 0009 gap.
2. `cf2fa368b326fc904bd97ed8641cdfed21052e63` — update current technical state.
3. `6aa37a7bcb3258f78cf60cb2387abed91d5a1cdc` — stage both common overlays before A0.
4. `d40cca313e552aaf574fc55187f9c5350754a7fd` — dual-overlay source exports/reverse proof discoverability.

The working container has no local `.git` repository and cannot resolve GitHub DNS; no local changes were altered. Remote state and workflow evidence were inspected through GitHub APIs. Current Actions inventory contains no active native guest.

## Native and host qualification state

- RETRY-12 immutable request `0ec7d719207215150e549aefee73d0db1f6fe7d6`, Run [51586046407](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51586046407): FAILURE at A0 LinuxKPI. Native drm_core sub-target compiled and its CTF metadata/link evidence exists; aggregate A0 acceptance FAILED, A1 did not start, and the independent A0 receipt, KVM post-check, final host inspection and seal were skipped.
- Host Runs #14–#17 (IDs `51613509968`, `51613593729`, `51613775382`, `51613873857`) failed at the pre-replay patch-series gate.
- Host Run #18 [51627112203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51627112203) failed a stale A0-tree assertion in the 24-test suite. Artifact `17784738816`, size 9,104 B, SHA-256 `469fd8d24595a4937d162e2d2683826267b073e8b27d831118a85044145cd676` verified; archive contains only logs, no source export/manifest receipt.
- Host Run #19 [51627177984](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51627177984) failed because the contract test still searched the obsolete single-common-overlay invocation string. No source-pair replay was qualified.

## Implementation assessment

The source now has an explicit `common_patches = numbered[7:9]` sequence and applies 0008+0009 before A0 export. Each A1 transition temporarily reverses both common patches to compare a pinned legacy root, then reapplies both and verifies exact restoration. A1-specific patches 0001–0007 plus the inventory delta are then applied once. That model is the correct shape, but it is not qualified yet.

The current tree/manifest pins remain pending. The current CTF generator/argv validation covers only `drm_core`; LinuxKPI and drm_helpers must each get a real pinned `gen-flags.sh` run, Makefile.uts `COMPILE.tu` argv capture, exact basename/dependency/source/object/depfile checks, and positive plus pristine-negative controls. The 24-test contract must be updated for the two-overlay function signatures and ordering. The A1 final-tree branch must pass runner `py_compile` and clean replay.

## Required next gate

Correct the source/test defects; run clean discovery to calculate exact A0 and A1 trees/manifests; update all contract/template/workflow pins; then run the complete host-only workflow. Host GCC probes must remain labelled `PASS_NON_NATIVE`. No RETRY-13 / attempt 14 immutable request or native guest is permitted until all host suites, three CTF target controls, both source exports and full reverse proof pass.

## Safety status

PCI Bus Master ownership/teardown and DDI FMA/access checking remain P0 OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI/private layout and detach/rollback remain unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API and physical CHUWI remain NOT TESTED.
