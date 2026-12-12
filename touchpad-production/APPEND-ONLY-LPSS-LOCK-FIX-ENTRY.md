# Append-only engineering journal entry — LPSS locking race fix

UTC: 2026-12-12T05:12:10Z
Repository: Cadiocto/WhateverXe-MiniBook-X-N150
Branch scope: touchpad-standalone (no write performed)
Pinned kernel: c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 / 9d4100ed5e07833d4ccabb21341749c11dbfb6ee

## Change

Fixed two shared-state races in usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c:

1. lpss_log_api_reject() previously dereferenced ready/suspended and DesignWare configuration state without a guaranteed sc_mutex hold.
2. lpss_i2c_transfer() previously unlocked sc_mutex then reread sc_suspended to select the rejection reason.

Added lpss_api_diag_snapshot_t, lpss_capture_api_diag_snapshot_locked(), and lpss_capture_api_diag_snapshot(). Snapshot members are copied under sc_mutex only. The unlocked wrapper asserts the mutex is not held before taking it, then copies and unlocks. The logger now receives const lpss_api_diag_snapshot_t * and only reads the local copy. Eight validation call sites use the wrapper. The not-ready/suspended path uses the locked helper and captures reject_reason before unlocking; after unlock it uses no shared state. lpss_reinitialize_locked() asserts MUTEX_HELD; transfer recovery and DDI_RESUME callers are under the mutex.

No MMIO fields were added to this software snapshot. No Provider ABI V2 or legacy ABI changes were made.

## Artifacts

- Final PATCH 0025: 108806 bytes; 21 diff paths; SHA256 5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345.
- Manifest 0001–0025: SHA256 7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c; count 25; historical 0001–0024 hashes unchanged.
- Locking regression: tests/test-lpss-locking.py; SHA256 7dd570d98cdb9bec194ad2e84ab2f2eb2e6b5a95d2fb8b0fa758c269b8f86096; 12/12 PASS.
- Negative control on pre-fix source detected logger shared-state reads and post-unlock sc_suspended read.
- Full acceptance results and exact commands are stored in evidence-locking-fix-final/.
- Fresh exact replay 0001–0025: PASS 25/25; log SHA256 e5031ca293b00ee9d5614d14b4a8a7f326b4aabe4feb9cbecb1498abdd11f3fb.
- ABI V2 regression unchanged: legacy raw request sizeof=40, alignment=8, all historical offsets PASS.

## State / limitations

No active processes at checkpoint. No commit, push, GitHub Actions, Build #40, kernel build, module packaging, physical install, I2C/MMIO/GPIO activity. The locking suite is a static production-source lock-discipline test; no Solaris kmutex_t concurrent runtime was executed on the host. Physical touchpad operation remains UNVERIFIED.


## 12 December 2026 — production release workflow integration

The production workflow was updated in a separate release workspace to validate and replay canonical patches 0001–0025 on the host before VM provisioning. It runs the saved LPSS locking, Provider V2, mapfile/export, error propagation, DesignWare executor and diagnostics, source-blocker, negative-control, manifest and read-only compatibility suites; each invocation has its own stdout/stderr/exit-code evidence. The OpenIndiana guest consumes the host-tested checkout. No commit/push/build has been started by this documentation entry.
