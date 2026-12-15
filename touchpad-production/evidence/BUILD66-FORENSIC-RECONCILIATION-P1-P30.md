# BUILD66 START_DET / STOP / FIFO forensic reconciliation (P1–P30)

## Purpose and evidence boundary

This dossier ties the physical Build66 observations to the P1–P30 production source. It distinguishes captured hardware facts, source behavior, synthetic host-model results, and unresolved hypotheses. It is not a declaration that START_DET or the long-read stall is fixed on the laptop.

The only accepted target remains illumos commit c893fd03ad8b8be59f62b9f3a1573835ff5b1b67, tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee. Hardware is Intel LPSS I2C3 at PCI 8086:54EB, ACPI path _SB.PC00.I2C3, TPAD child XXXX0000, I2C address 0x2c. The observations are not one atomic register snapshot. S0/S1/S2 are ordered independent MMIO reads with per-register validity; atomic=no must remain explicit.

## Build66 stale-interrupt observation

After a successful combined HID Descriptor transaction (write=2, read=30), a subsequent four-byte request failed during target preparation:

- IC_RAW_INTR_STAT = 0x00000510.
- STALE_MASK = 0x00007ECB.
- RAW & STALE_MASK = 0x00000400.
- The only intersecting bit is START_DET (0x400). ACTIVITY (0x100) and TX_EMPTY (0x10) do not intersect.
- The request reports status=STALE_INTERRUPT, prepare_rc=-1, tx_started=0, commands_attempted=0, planned=0, written=0, bytes_rx=0, polls=1.

Therefore this request did not submit DATA_CMD and did not reach the bus. The same stale rejection was observed again on the subsequent request. This is a pre-transfer retarget rejection, not a failed four-byte bus transaction.

**Source mapping.** The stale decision is in dw_i2c_retarget.c, principally check_idle_and_empty() and dw_i2c_retarget(). The mask intentionally remains fail-closed and includes START_DET.

**What P29 corrected.** dw_i2c_retarget.c moves expected START/STOP/ACTIVITY latch retirement to their dedicated read-to-clear registers, only after idle/empty checks. It re-samples RAW after clearing and fails closed if a new event races cleanup. In intel_lpss_i2c.c, lpss_dw_configure() / readiness verification no longer uses broad IC_CLR_INTR. Pending TX_ABRT is handled separately: capture TX_ABRT_SOURCE first, read only IC_CLR_TX_ABRT, and revalidate readiness. P29 does not delete START_DET from the stale mask.

**What P29 only diagnoses.** It records validity for RAW, STATUS, TXFLR, RXFLR and TX_ABRT_SOURCE. It did not capture INTR_STAT, INTR_MASK and ENABLE with RAW, and it did not provide the before-clear / after-clear / next-request triplet. P29 alone cannot distinguish an ineffective clear from a newly asserted START_DET or a different controller lifecycle phase.

## Recovery paradox

Build66 recovery/configure logs reported private-block initialization, DesignWare component probe and controller configuration completed, with provider ready. Binary/source review found a read of IC_CLR_INTR in the earlier configure/recovery path. Yet the next request again saw RAW 0x510 and failed on START_DET.

A successful configure log does not prove that the latch was retired and remained retired. The Build66 evidence has no immediate post-clear sample and no sample immediately before the next stale decision. It cannot distinguish:

1. the old global read-to-clear did not retire START_DET;
2. it retired the old latch, then a new START_DET edge occurred;
3. reset, reinitialization, probe or enable changed/reasserted interrupt state;
4. software observations were taken at different times and treated as one state.

P29 removes the broad clear and introduces individual clears plus revalidation. That is a source-level correction, not proof that the physical 8086:54EB clears the latch. The recovery paradox remains open until real S0/S1/S2 hardware samples exist.

## P30 S0 / S1 / S2 evidence

P30 adds observations and keeps the START_DET stale check:

- **S0:** after STOP has been observed, planned RX data consumed, controller idle and TX/RX FIFOs empty; read RAW, INTR_STAT, INTR_MASK, ENABLE, STATUS, TXFLR, RXFLR and TX_ABRT_SOURCE immediately before the existing IC_CLR_STOP_DET read.
- **S1:** read those same fields immediately after IC_CLR_STOP_DET. No additional read-to-clear occurs between the STOP clear and S1.
- **S2:** at the first next-request retarget idle-check, read those same fields before the stale decision and before any cleanup clear. S2 RAW is the value used for that first stale decision. The separate post-clear RAW re-sample remains to detect a newly asserted event.

The snapshots do not read IC_CLR_INTR, IC_CLR_START_DET, IC_CLR_STOP_DET or IC_CLR_ACTIVITY as part of the snapshot itself. TX_ABRT_SOURCE is captured before its specific abort clear. Every register has an independent validity flag; unavailable is not zero. Reads are ordered but not atomic; log order and atomic=no must be preserved.

Interpretation of future physical logs:

- S0 START_DET absent; S1 present: investigate the clear and adjacent state transition.
- S0 present; S1 absent: the STOP clear may have retired the latch; correlate register semantics and transfer lifecycle.
- S0 and S1 absent; S2 present: START_DET appeared after S1; correlate the time and request boundary.
- S1 already present or S2 remains present: inspect INTR_MASK/INTR_STAT/ENABLE, reset/configure and whether the same latch is reasserted or a new event occurs.
- Invalid field: unavailable, never infer a zero.

These are discriminators for future evidence, not conclusions about Build66.

## Physical FIFO / DATA_CMD stall

The earlier 686-byte Report Descriptor attempt failed on physical hardware. The observed failure family includes TXFLR=62, RXFLR=1, about 69 attempted DATA_CMD words and only about three RX bytes consumed. Other requests timed out waiting for STOP with DATA_CMD words still queued. This is a separate failure from the four-byte stale rejection, which occurred before command submission.

**P27 production-source change.** In dw_i2c_exec.c, after sampling RXFLR and draining exactly the observed entries, the executor passes zero for that already-drained RX level into dw_i2c_plan_fill(). It avoids taking another RXFLR sample and combining a newer FIFO level with planner counters tied to the earlier sample. This corrects the double-accounting path demonstrated by the P26 negative control.

**A/B/C model evidence.** The bounded synthetic controller reproduces the P26 failure signature (attempted=69, bytes_rx=3, TXFLR=62, RXFLR=1). P27 completes the same model schedule (688 commands, 686/686 RX bytes), with boundary cases also covered. P26 is retained as a negative control. This is a model result only; it does not prove physical FIFO fetch progress.

**Production mechanism to inspect.** The executor checks abort/raw state, samples and drains RXFLR, updates received/read-pending accounting, samples TXFLR, computes free TX slots, calls dw_i2c_plan_fill(), writes DATA_CMD and then checks STOP/idle/empty completion. A physical stall can occur if the controller stops fetching queued DATA_CMD words (TXFLR remains high while RXFLR and received bytes stop advancing), if outstanding READ commands are retired incorrectly, if FIFO samples/accounting epochs diverge, or if STOP completion is awaited while commands remain queued. P27 addresses stale/double RXFLR accounting; it does not identify which physical mechanism occurred on this laptop.

The MMIO wrapper uses DDI register access handles with strict-order access, ddi_get32 / ddi_put32 and access-handle checks. That argues against an obvious missing ordering flag, but it does not prove device-specific ordering, clock, watermark or hardware behavior. No extra barrier, arbitrary FIFO threshold or weakened STOP wait is justified by the current log.

The next physical capture must correlate every poll around a stall: DATA_CMD values/writes; TXFLR before and after each batch; RXFLR before each drain; STATUS; RAW/INTR/MASK; read_pending, read_issued, read_received, read_consumed; commands_attempted, commands_written; abort source validity; STOP observation and final controller state. Each read needs order/time and validity; never label separately sampled registers as an atomic snapshot.

## P1–P30 production-source reconciliation

| Patch set | Production source / symbol | Relation to Build66 | Status |
|---|---|---|---|
| P2–P4 | usr/src/uts/intel/intel_lpss_i2c/ — LPSS PCI/provider build, aliases and DesignWare probe | Establishes the real I2C3 provider path for PCI 8086:54EB. | Foundation; physical attach still needs verification. |
| P10, P25 | intel_lpss_i2c.c raw provider dispatch; dw_i2c_exec.c/.h request validation; common I2C nexus/controller interfaces | Preserves legacy request ABI and separates global 4096-byte ceiling from provider 256-byte cap and tagged V2 long-read path. | P25 V0/V1/V2 ABI and cap contracts remain. No public layout change in P29/P30. |
| P26 | dw_i2c_exec.c, dw_i2c_plan.c — combined raw-v2 read planning and DATA_CMD scheduling | Enables a single combined 686-byte transaction. | Kept as P27 baseline and negative control. |
| P27 | dw_i2c_exec.c — RXFLR sampling/drain, read_pending, TX free-space and dw_i2c_plan_fill() loop | Fixes the synthetic stale/double-accounting signature. | Model positive control passes; physical fetch/backpressure is unproven. |
| P28 | dw_i2c_retarget.c — check_idle_and_empty(), dw_i2c_retarget_verify_ready(); intel_lpss_i2c.c recovery/configure | Adds readiness and stale-interrupt fail-closed checks. | Correctly blocks request submission, but did not explain START_DET after recovery. |
| P29 | dw_i2c_retarget.c lifecycle helpers; intel_lpss_i2c.c — lpss_dw_configure(), lpss_prepare_target(), failure snapshots | Removes global IC_CLR_INTR, uses dedicated clears, captures abort source before abort clear and retains stale START_DET decision. | Corrects source lifecycle; physical clear/re-latch remains unresolved. |
| P30 | dw_i2c_exec.c/.h — STOP and S0/S1; dw_i2c_retarget.c/.h — S2 and stale decision; intel_lpss_i2c.c — validity-aware serialization | Adds INTR_STAT, INTR_MASK, ENABLE and the three observations. | Model verifies ordering/validity; only physical S0/S1/S2 can explain the paradox. |

## Release interpretation

P30 adds observability and an explicit STOP lifecycle. A/B/C host models and negative controls are not hardware acceptance. Neither the START_DET recovery paradox nor physical FIFO stall is declared fixed. The release still requires exact P1–P30 replay, complete host qualification, actual OpenIndiana kernel module compile/link and offline package integrity. Hardware acceptance remains pending until the owner observes: 30-byte HID Descriptor; completed SET_POWER; RESET acknowledgement; complete single combined 686-byte Report Descriptor; successful tp_iichid attach; input path; physical cursor movement, buttons and contact-baseline behavior.
