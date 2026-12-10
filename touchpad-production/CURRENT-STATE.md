# CHUWI MiniBook X N150 — Current Engineering State

**As of:** 10 December 2026, after PATCH 0024 preflight and Build #38 host failure  
**Target:** OpenIndiana Hipster 2026.10, x86_64/amd64  
**Immutable illumos kernel:** `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Expected tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`  
**Runtime identity:** `illumos-c893fd03ad`  
**Repository/branch:** `Cadiocto/WhateverXe-MiniBook-X-N150` / `touchpad-standalone`

## Objective

Get the built-in touchpad physically working. A passing module build or a
bound DDI node is not physical acceptance.

## Verified baseline

- Branch before PATCH 0024: HEAD `2b51fc3daaec6bf8f912e2d965c388933de9b45e`, tree `fb38369bf8ed81dd794585e2de977996b4898c52`.
- Production Build #37: run `48417020548`, workflow `444050016`; SUCCESS. The 23-patch series replayed against the pinned target, full nightly passed, all three modules were verified, and an installable package was produced.
- Run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48417020548
- Artifact ID `16343822563`, `chuwi-touchpad-production-48417020548`.
- Installed module hashes match the artifact: i2cnex `47824c6686e1f831c69fcbc01722f7be10e576a871496c38e74b4071843b51e8`; intel_lpss_i2c `b03ee15ef14bbeedfe4e3ab9556ff8c59d4450180d683a0aaa5d39a3f3e39ad1`; tp_iichid `0681d787fcfd1d5f907c162d4a67a87a0f3a23b23817a6130d86aa6b6cc5b562`.

## Build #37 post-install runtime facts

The owner-provided report `CHUWI-TOUCHPAD-BUILD37-DEEP-DIAG-20261210T060824Z.txt`
confirms:
- PCI `8086:54EB` at `00:15.3` binds to `intel_lpss_i2c`.
- Native `i2cnex` controller and port instances are children under 54EB.
- Firmware child `XXXX0000` binds to `tp_iichid`.
- Child properties include I2C address `0x2c`, speed `400000` Hz, HID config register `0x20`, and `acpi-gpio-count=0`.
- The first HID descriptor fetch fails with generic I2C core code 1; HID descriptor decoding, VID/PID check, Report Descriptor retrieval, and input polling are not reached.
- The old log does not identify a controller-level NACK, BUS_BUSY, timeout, or other specific cause.

## PATCH 0024 — I2C error observability

The adapter previously discarded `i2c_error_t.i2c_ctrl` and could return success
when `i2c_client_transfer()` returned false but the core error was NULL/OK.
PATCH 0024:
- logs phase, 7-bit address, write/read lengths, and raw `i2c_error` + `i2c_ctrl`;
- instruments all five transfer forms, including the failing repeated-START read;
- returns `EIO` for a failed transfer without a nonzero core error;
- adds no retries, extra I2C operation, register access, GPIO read, AML call,
  bus scan, address change, or SMBus fallback.

Expected HID descriptor failure log:
`I2C_RAW_FAIL phase=write-restart-read addr=0x2c write=2 read=30 core=1 ctrl=N`.
Decode the actual numeric `ctrl` against the pinned illumos I2C enum.

## Acceptance gates

| Gate | State | Evidence still required |
|---|---|---|
| P0 — provider attach | PASS at runtime | 54EB binds to `intel_lpss_i2c` |
| P1 — native I2C child chain | PASS at runtime | i2cnex controller/port and firmware child beneath 54EB |
| P2 — HID transaction/descriptor | BLOCKED | Capture core/controller error; diagnose the failing transfer |
| P3 — production modules/package | PASS for Build #37 | Build #37 full-nightly and module/package verification |
| P4 — physical input | NOT PASSED | Built-in cursor motion and physical left/right clicks |

## Invariants

Keep the target kernel commit/tree exact. Do not change unrelated branches,
AX101/Wi-Fi, firmware API, or pinned dependencies. No SMBus fallback,
synthetic device node, hardcoded replacement address, speculative MMIO, bus
scan, or unverified AML execution. Do not claim physical touchpad success
until the owner confirms it.


## Build #38 — PATCH 0024 preflight and host runner failure

- Run #38: `48544288817`, commit `d3a71b5a97a0dfd55fc7a03c13ec917b690c61e9`; https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48544288817
- All host preflight checks passed: 24 patch hashes/syntax, source blocker regressions, HID/ACPI descriptor contract, ACPI PNP ID tests, DesignWare diagnostics, and synthetic 24/24 patch replay.
- The VM action then failed before creating/booting OpenIndiana. GitHub's `ubuntu-latest` runner resolved to Ubuntu 26.04.1; the action's host prerequisite install could not locate `qemu-utils`, `qemu-system-x86`, or `ovmf`, including after its retry. The upload step found no build logs/artifacts.
- Therefore Build #38 did not test exact-target 24-patch replay, did not compile illumos, and produced no modules or package. No source/driver regression is indicated by the failure.
- Workflow fix: pin `runs-on` to `ubuntu-24.04`, a still-supported hosted image, and label the host preflight as 24 patches. The OpenIndiana guest remains `202610-build`, x86_64, 8 GiB/4 CPU; illumos target commit/tree remain immutable.
- Next CI result must establish exact-target replay of all 24 patches, full nightly, three module checks, and package verification before a new installer is installed. Physical touchpad acceptance remains NOT PASSED.
