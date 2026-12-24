# GPU-RUN012 — Run #36 strict host stopped at canonical C/H mirror guard; model directory corrected

**Run:** [51680577609](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680577609)  
**Source commit:** `b3d4e56247b83c812fbd85cc646809f1ae41fcc7`  
**Date:** 2026-12-25

## Verified results before the stop

- New FMA/config review-patch static tests: **10/10 PASS**.
- Exact pinned upstream DRM checkout succeeded at `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`.
- `git apply --check` for `gpu-n150/patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch` passed (step 5 completed SUCCESS).
- Existing host control/source tests: all nine groups passed (61 tests total).
- A0 common CTF overlay export and all three host-only CTF smoke targets passed NON_NATIVE.
- Source-pair replay then stopped with exact message `STOP C/H mirrors`, before final A1 export/INPUTS receipt.

## Root cause

The target-independent Bus Master model's `.c/.h` files were placed under `gpu-n150/memory/`. The immutable `stage_pair.py` source contract intentionally requires exactly 14 `adln_*.[ch]` mirrors in that directory, byte-identical to the pinned upstream candidate sources. The two standalone model files increased that inventory to 16 and correctly tripped the guard. The stage-pair script/pins were not wrong and no A1 source content was modified.

## Correction

The Bus Master model and header are relocated to the isolated `gpu-n150/p0/` directory, outside the canonical production memory-mirror inventory. The model test remains under `gpu-n150/tests/`; its runner now compiles the source/header from `gpu-n150/p0/`. The strict host workflow now runs the Bus Master 19-case GCC/UBSan suite before source-pair replay.

The original 19/19 PASS result remains valid for the exact same source bytes; the path relocation does not change model semantics. The next strict host Run #37 must show:
1. FMA review contract tests 10/10 PASS;
2. `git apply --check` PASS against the exact upstream pin;
3. Bus Master model 19/19 PASS;
4. strict stage-pair A0/A1 source replay, 14 C/H mirror check and reverse proof PASS.

## Qualification boundary

Run #36 is a host-only source validation FAILURE caused by a repository directory boundary violation. It is not a native OpenIndiana build and not a driver runtime failure. No physical hardware, PCI config write, BAR/MMIO, DMA, attach/probe or GPU submission took place. FMA/config and Bus Master P0 remain OPEN pending Run #37 and later native integration.
