# CHUWI MiniBook X N150 — Current Engineering State

**As of:** 13 December 2026, Build #52 runtime diagnostics and PATCH 0026 correction  
**Target:** OpenIndiana Hipster 2026.10, x86_64/amd64  
**Immutable illumos kernel:** `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Expected tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`  
**Runtime identity:** `illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Repository/branch:** `Cadiocto/WhateverXe-MiniBook-X-N150` / `touchpad-standalone`


## Current release state — 13 December 2026

The production source is moving to canonical series **0001–0026**. PATCH 0001–0025
remain unchanged. PATCH 0026 separates the 256-byte write/FIFO working bound
from the total read length: tagged raw-v2 reads can stream up to 4096 bytes
through bounded DesignWare FIFO batches; legacy and raw-v1 stay at 256 bytes.

- PATCH 0025 SHA-256:
  `e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d`.
- PATCH 0026 SHA-256:
  `68f2199686386c7825e444cedefa1ec180c849c52ed99ebfdf37d0e43d8553d1`.
- Canonical manifest SHA-256:
  `b72f674299d5388923c6766c96815decb698a4387e30625238916e50ca19de42`.
- Exact target commit/tree remain immutable: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` /
  `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Build #52: run `49092158431`, commit `b42e695643566c4a057f6afd7877d9f77917b41c`, CI SUCCESS; artifact `16669395145`.
- Build #52 physical diagnostics: PCI 8086:54EB and both i2cnex levels are bound; the XXXX0000 HID child is materialized. The 30-byte HID descriptor read succeeds. The subsequent 686-byte Report Descriptor read is rejected by the LPSS 256-byte provider cap before hardware access; `tp_iichid` attach then fails.
- PATCH 0026 changes only DesignWare read-length validation/planning and the LPSS tagged raw-v2 read ceiling. It keeps writes, raw-v1/legacy limits and FIFO working buffers capped at 256, and preserves the single combined I2C transaction.
- The C harness now includes a 686-byte read assertion requiring exactly one repeated START and one final STOP, plus rejection above 4096 bytes. Physical acceptance remains NOT PASSED until a new package is installed and tested.
- Legacy `i2c_raw_req_t` remains 40 bytes, alignment 8, with all original offsets. Tagged request metadata remains out-of-line in `i2c_raw_req_v2_t`.
- The final LPSS snapshot helper copies readiness, suspend state and software
  executor configuration while `sc_mutex` is held. Logging consumes only the
  local snapshot. No MMIO access is added to the snapshot.
- Build #52 passed the prior 25-patch production replay, full nightly, ELF/CTF,
  dependency and package-verification gates. PATCH 0026 is a new post-diagnostic
  correction and requires its own complete production build before acceptance.
- The production fail-closed gate is now dynamic: a shared shell helper is
  exercised by a controlled Bash harness. The success control exits 0; four
  negative cases (nightly exit 27, packaging exit 31, module verification,
  and clean ZIP re-extraction exit 33) all exit nonzero and cannot reach
  production acceptance success.
- Workflow contract, YAML syntax, Python source syntax, shell/package script
  syntax and release-file checks are run by the single production workflow.
  Build #52 CI success is not a physical touchpad test.

### Production release gates

| Gate | State | Evidence / next requirement |
|---|---|---|
| P0 — source integration | PATCH 0026 prepared | PATCH 0025 retained; PATCH 0026 SHA and source contract checks |
| P1 — exact-target replay | PENDING Build #53 | 26/26 full non-shallow replay against the pinned target |
| P2 — host regression | PENDING Build #53 | 686-byte single-transaction C harness, ABI/error/source blockers, and compatibility checks |
| P3 — OpenIndiana production build/package | Build #52 PASS; Build #53 pending | Full nightly, exact modules, ELF/CTF, dependencies, installable ZIP and updated identity manifest |
| P4 — physical touchpad acceptance | NOT PASSED | After Build #53 install: verify descriptor read, relative motion and physical left/right clicks |

The release workflow remains restricted to `touchpad-standalone` and uses
OpenIndiana `202610-build`, x86_64, 8 GiB/4 CPU. It uploads host and guest logs
with `if: always()` and serializes production runs without cancelling an
in-progress build. The next update is a single compare-and-swap fast-forward
commit; it triggers exactly one Build #53. The full repository commit and run
ID will be recorded in the resulting `BUILD-IDENTITY.txt` and build summary.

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


## Historical record: Build #38 — PATCH 0024 preflight and host runner failure

The 24-patch counts below describe the canonical series as it existed on 10 December 2026. They are historical and are superseded by the current 26-patch release state documented at the top of this file.

- Run #38: `48544288817`, commit `d3a71b5a97a0dfd55fc7a03c13ec917b690c61e9`; https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48544288817
- At that time, host preflight passed the 24 patch hashes/syntax and the then-current source/descriptor checks.
- The VM action then failed before creating/booting OpenIndiana. GitHub's `ubuntu-latest` runner resolved to Ubuntu 26.04.1; the action's host prerequisite install could not locate `qemu-utils`, `qemu-system-x86`, or `ovmf`, including after its retry. The upload step found no build logs/artifacts.
- Therefore Build #38 did not test a full exact-target replay, did not compile illumos, and produced no modules or package. No source/driver regression is indicated by the failure.
- The subsequent workflow was pinned to `ubuntu-24.04`; the current host preflight and canonical manifest now require all 26 patches. The OpenIndiana guest remains `202610-build`, x86_64, 8 GiB/4 CPU; illumos target commit/tree remain immutable.
- The later Build #39 and final PATCH 0025 work supersede this historical next-step statement. Build #53 must establish 26-patch replay, full nightly, three module checks, and package verification. Physical touchpad acceptance remains NOT PASSED.


## Build #39 root cause — confirmed 4096/256 mismatch

Production Build #39 had a successful CI conclusion, but the owner-installed
module set failed the first HID Descriptor transfer. The raw failure showed
`phase=write-restart-read`, address `0x2c`, write length 2, read length 30,
`core=1`, `ctrl=2`. This was not evidence of a NACK. The compatibility path
passed a 4096-byte DesignWare maximum while `DW_I2C_REQ_MAX` was 256, causing
`valid_request()` to reject before the ordinary transfer planner, wait-idle,
prepare-target and DATA_CMD command path. The provider translated the failure
to the generic controller-driver error. Recovery can still perform MMIO, so
this report does not claim that absolutely no MMIO was read. PATCH 0025 aligns
LPSS and DesignWare at 256 while preserving generic `I2C_RAW_REQ_MAX=4096`.

## Build #40 result and Build #41 Git trust correction — 12 December 2026

Build #40 (`48950097948`, commit `a6bde5657b91f10a3a0ef8880a79fdbd0cf74bb2`) failed in the first guest-runner command before nightly. The host preflight/replay passed and OpenIndiana provisioning completed. The exact failure was Git safe-directory ownership rejection of the sshfs-mounted pinned illumos checkout.

The production runner now:
- logs guest UID/groups and numeric owner of the verified target and its `.git`;
- adds only the exact `$TARGET` path to global `safe.directory` if missing;
- checks the resulting configuration and explicitly rejects wildcard entries;
- verifies and logs exact HEAD, tree and non-shallow state before build execution.

A real Git ownership-boundary regression was added to host preflight. It proves an untrusted foreign-owned repository is rejected, the one exact whitelisted fixture works, and a second unlisted repository remains rejected. No ownership changes are made to the actual exact-target checkout.

The fresh host preflight completed with `HOST_PREFLIGHT=PASS`, 25/25 exact-target replay, 26 recorded commands and 0 failures. PATCH 0025 and canonical manifest hashes are unchanged. Physical touchpad acceptance remains UNVERIFIED.
