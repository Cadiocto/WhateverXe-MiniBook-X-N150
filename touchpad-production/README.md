# CHUWI MiniBook X N150 — native OpenIndiana touchpad driver

This publication contains the Phase D–H kernel source candidate, the ordered patch series, and the production OpenIndiana build/package workflow.

## Immutable target
- OpenIndiana Hipster 2026.10, x86_64
- illumos commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- illumos tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- kernel identity: `illumos-c893fd03ad`

## Driver path
`Intel LPSS I²C3 -> i2cnex firmware child -> tp_iichid -> HID report parser -> HMT -> pointer/VUID -> STREAMS Firm_event`.

## Source layout
- `driver/`: canonical Phase H source overlay and Makefile integration reference.
- `patches/`: corrected patches 0014–0017 and encoded immutable Phase D–G / Phase H patches 0001–0013 source bundle.
- `package/`: installer, uninstaller, rollback, package manifest and integrity verification.
- `.github/workflows/build-touchpad-production.yml`: exact-target application/build/package pipeline.

## Build acceptance
A source publication is not a built driver. Acceptance requires a completed production Actions run that applies all 17 patches to a fresh exact-target checkout, compares the integrated source to this overlay, builds the native kernel modules, verifies ELF/CTF/dependencies, and uploads the installable package.

Physical installation and hardware testing are intentionally NOT RUN. The installer does not load modules or access the touchpad controller.
