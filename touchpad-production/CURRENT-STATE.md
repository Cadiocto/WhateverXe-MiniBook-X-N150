# CHUWI MiniBook X N150 — Current Engineering State

**As of:** 12 December 2026, final PATCH 0025 integration and production release preflight  
**Target:** OpenIndiana Hipster 2026.10, x86_64/amd64  
**Immutable illumos kernel:** `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Expected tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`  
**Runtime identity:** `illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Repository/branch:** `Cadiocto/WhateverXe-MiniBook-X-N150` / `touchpad-standalone`


## Current release state — 12 December 2026

The canonical series is now **0001–0025**. PATCH 0001–0024 remain unchanged;
PATCH 0025 is the final production patch and includes Provider ABI V2, I2C
error propagation and request-correlated DesignWare/LPSS diagnostics, the
4096/256 transfer-limit correction, and the LPSS diagnostic snapshot locking
race fix.

- PATCH 0025 SHA-256:
  `5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345`.
- Canonical manifest SHA-256:
  `7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`.
- Exact target commit/tree remain immutable: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` /
  `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Latest saved exact-target replay after the LPSS fix: 25/25 PASS, no
  conflicts, no target HEAD/tree change, and `git diff --check` PASS.
- Saved host regression evidence: LPSS locking 12/12 plus old-source negative
  control; DesignWare C harness 44 assertions; Provider V2 25/25; mapfile
  export 9/9; i2cnex error harness 9/9; source blockers 115 PASS; DesignWare
  probe diagnostics 20 PASS; read-only compatibility helper with zero
  source mutations; and negative controls for ABI break, 4096/256 regression
  and false-success error propagation.
- Legacy `i2c_raw_req_t` remains 40 bytes, alignment 8, with all original
  offsets. Tagged request metadata is separate in `i2c_raw_req_v2_t`.
- DesignWare and LPSS accept no more than 256 bytes per direction. The generic
  I2C request API limit remains 4096 bytes.
- The final LPSS snapshot helper copies readiness, suspend state and software
  executor configuration while `sc_mutex` is held. Logging consumes only the
  local snapshot. No MMIO access is added to the snapshot.
- Final local release preflight on a fresh clean, non-shallow exact-target
  clone: 25 recorded commands, 0 failed commands; exact replay 25/25, no
  conflicts, target HEAD/tree unchanged, and `git diff --check` PASS.
- The production fail-closed gate is now dynamic: a shared shell helper is
  exercised by a controlled Bash harness. The success control exits 0; four
  negative cases (nightly exit 27, packaging exit 31, module verification,
  and clean ZIP re-extraction exit 33) all exit nonzero and cannot reach
  production acceptance success.
- Workflow contract, YAML syntax, Python source syntax, shell/package script
  syntax and required release-file checks are included in those 25 commands.
  This is host preflight evidence only, not a Build #40 result.

### Production release gates

| Gate | State | Evidence / next requirement |
|---|---|---|
| P0 — source integration | PASS in canonical source | PATCH 0025 SHA and source contract checks |
| P1 — exact-target replay | PASS in saved host evidence | 25/25 full non-shallow replay; the integrated workflow repeats it on the CI runner |
| P2 — host regression | PASS in saved host evidence | Host evidence above; workflow now runs all suites before the VM |
| P3 — OpenIndiana production build/package | NOT RUN for Build #40 | Requires the single push-triggered workflow Build #40, full nightly, ELF/CTF, dependency and ZIP checks |
| P4 — physical touchpad acceptance | UNVERIFIED | Owner must test HID descriptor read, relative motion, baseline reset and physical left/right clicks |

The release candidate workflow is restricted to `touchpad-standalone` and
uses OpenIndiana `202610-build`, x86_64, 8 GiB/4 CPU. It uploads host and guest
logs with `if: always()`. At the publication point represented by this source
snapshot, Build #40 has not yet run. The branch update must be a single
compare-and-swap fast-forward commit on `touchpad-standalone`; the push event
is the only Build #40 trigger and no manual dispatch is permitted. The exact
repository commit and run ID are written to the build artifact's
`BUILD-IDENTITY.txt` and `build-summary.txt`; those runtime identities are
intentionally not guessed in this source document.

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

The 24-patch counts below describe the canonical series as it existed on 10 December 2026. They are historical and are superseded by the current 25-patch release state documented at the top of this file.

- Run #38: `48544288817`, commit `d3a71b5a97a0dfd55fc7a03c13ec917b690c61e9`; https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48544288817
- At that time, host preflight passed the 24 patch hashes/syntax and the then-current source/descriptor checks.
- The VM action then failed before creating/booting OpenIndiana. GitHub's `ubuntu-latest` runner resolved to Ubuntu 26.04.1; the action's host prerequisite install could not locate `qemu-utils`, `qemu-system-x86`, or `ovmf`, including after its retry. The upload step found no build logs/artifacts.
- Therefore Build #38 did not test a full exact-target replay, did not compile illumos, and produced no modules or package. No source/driver regression is indicated by the failure.
- The subsequent workflow was pinned to `ubuntu-24.04`; the current host preflight and canonical manifest now require all 25 patches. The OpenIndiana guest remains `202610-build`, x86_64, 8 GiB/4 CPU; illumos target commit/tree remain immutable.
- The later Build #39 and final PATCH 0025 work supersede this historical next-step statement. Build #40 must establish 25-patch replay, full nightly, three module checks, and package verification. Physical touchpad acceptance remains NOT PASSED.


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
