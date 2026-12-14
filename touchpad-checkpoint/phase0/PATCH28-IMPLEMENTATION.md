# PATCH28 — DesignWare STOP, recovery and post-error transaction

## Confirmed software defect

The Build65 trace shows four DATA_CMD entries written, but STOP_DET was not observed, TXFLR remained four, and the request timed out. The logged IC_STATUS=0x6 was inherited from the earlier wait-idle observation: the old STOP wait did not refresh STATUS, so it was not a final simultaneous register snapshot. The trace alone does not establish why physical hardware stopped draining TX FIFO.

Source analysis identified a separate reproducible executor defect: a STOP_DET latch left by a previous request could be cleared and nevertheless counted as completion of the current request. A modeled controller that did not execute newly written commands could consequently return SUCCESS with all four commands still in TX FIFO. Also, the success path treated a complete command plan as sufficient without proving the current STOP plus fresh idle and empty FIFO state.

## PATCH28 behavior

* A pre-existing STOP_DET is acknowledged during the idle check, but is not attributed to the next transfer.
* STOP_DET is accepted only after the current request has started command submission.
* Completion requires current-request STOP_DET, a fresh STATUS showing idle/TX FIFO empty, and fresh TXFLR/RXFLR both zero.
* A failed transaction captures a separate best-effort exit snapshot (RAW_INTR_STAT, STATUS, TXFLR, RXFLR, CON, TAR, ENABLE and ENABLE_STATUS); this does not overwrite the primary error.
* Recovery verifies ENABLE/ENABLE_STATUS, master/restart/slave-disable mode, supported speed, idle, TFE, empty FIFOs and cleared stale interrupt causes before LPSS publishes ready. Failed verification is fail-closed.

The HID SET_POWER command register is obtained from physical HID-over-I2C Descriptor bytes at offset 16 by the existing wire parser. PATCH28 does not hardcode 0x20; that value is the HID Descriptor Register.

## Changed production files

1. `dw_i2c_exec.c` / `.h`: request-scoped STOP detection, strict completion, and exit snapshot.
2. `dw_i2c_retarget.c` / `.h`: post-recovery controller state verifier and documented register/bit expectations.
3. `intel_lpss_i2c.c`: do not publish ready until the verifier succeeds.

## Evidence scope

The C harness compiles the production DesignWare planner/executor/retarget sources and models independent TX FIFO enqueue and controller execution. It covers successful four-byte SET_POWER OFF, stale STOP, no progress timeout, TX_ABORT, MMIO errors, bounded delayed STOP, recovery state validation, and sequential post-recovery transactions. The attach/cleanup sequence in that harness is a controlled host model, not a call into the live illumos DDI attach path and not a physical I2C bus test.

Local evidence: 21 C assertions and 11 source-contract assertions passed with exit code 0; a pre-PATCH28 negative control reproduced the stale-STOP false success with exit code 0. The isolated GitHub workflow repeats P1-P26 baseline preflight and applies P27/P28 sequentially to the exact pinned source before rerunning combined tests.

Physical cause of original controller non-progress and physical touchpad acceptance remain unverified until the new package is installed and diagnostics are collected on the laptop.
