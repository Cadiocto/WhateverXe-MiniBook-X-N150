# Build68 follow-up — executor audit checkpoint

Date: 2026-12-15

## Scope and immutable identity

- Repository: `Cadiocto/WhateverXe-MiniBook-X-N150`
- Follow-up branch: `agent/build68-followup-log-shutdown-input-20261215`
- Follow-up base: `892b5504c5192205b4053369fae5797c5b6b8832`
- Build68 source tree: `423d19cf30da2676645670e3746d2fd124d90c1e`
- Required illumos commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- Required illumos tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- Production branch observed during this audit: `touchpad-standalone` at `1dc64d534b37529b07f81c4bc7e02a2ff78bc191`.

No production branch or pinned kernel ref was changed. No Build68 production build was started. No native hardware operation or I²C scan was performed. P1–P31 remain untouched.

## Owner result and supplied evidence

The required handoff documents were read in the requested order:

1. `00_START_HERE/README-FIRST.md`
2. `UPDATE-2026-12-15-OWNER-RESULT.md`
3. `06_EXECUTOR_REFERENCE/README-EXECUTOR-REFERENCE.md`

The first document contains an older statement that current Build68 diagnostics were not yet supplied. The dated owner update supersedes that statement; the attachment archive includes the two post-reboot diagnostic tarballs and photographs.

The latest owner result confirms:

- `i2cnex`, `intel_lpss_i2c`, and `tp_iichid` are loaded/attached.
- ACPI child `XXXX0000` is attached to `tp_iichid`.
- The mouse minor exists: `XXXX0000@0,2c:mouse`.
- HID initialization completed and the driver polls the device.
- The owner still observes no physical cursor movement.
- The owner still cannot complete a normal OS shutdown and has had to use the physical power button.

These are separate states: driver attach/HID initialization are confirmed; pointer delivery and shutdown are not.

### LPSS diagnostic flood — counted from the principal trace

Primary input file: `14-build68-touchpad-trace.txt` in the supplied Build68 diagnostic archive.

The file contains 47,149 lines (12,778,195 bytes). Exact matching line counts:

| Diagnostic record | Count |
|---|---:|
| `LPSS_START_DET_S0` | 8,567 |
| `LPSS_START_DET_S0_FIFO` | 7,231 |
| `LPSS_START_DET_S1` | 4,867 |
| `LPSS_START_DET_S1_FIFO` | 4,842 |
| `LPSS_START_DET_S2` | 8,584 |
| `LPSS_START_DET_S2_FIFO` | 8,580 |
| `LPSS_RECOVERY` | 250 |
| `LPSS_CONTROLLER_CONFIG` | 154 |
| `LPSS_EXEC_FAIL` | 50 |
| `LPSS_TARGET_PREPARE_FAIL` | 25 |
| `LPSS_API_REJECT` | 7 |
| `I2C_RAW_OK` | 34 |

The `I2C_RAW_OK` lines are sampled diagnostics, not the total number of reads. The other supplied `messages` and `dmesg` files overlap the principal trace and have not been added to these counts.

Observed normal snapshot pattern:
- S0: RAW `0x710`, INTR_STAT `0`, INTR_MASK `0`, ENABLE `1`.
- S1: RAW `0x510`, INTR_STAT `0`, INTR_MASK `0`, ENABLE `1`.
- S2: RAW `0x510` (one sample `0x10`), INTR_STAT `0`, INTR_MASK `0`, ENABLE `1`.
- On the FIFO snapshot subsets: STATUS `0x6`, TXFLR `0`, RXFLR `0`, TX_ABRT_SOURCE `0`.

RAW `0x510` by itself is not evidence of a failed transaction. In the supplied samples the masked interrupt status and FIFO/controller state were normal.

## Finding A — exact cause of the LPSS log flood

**Confirmed source-level root cause: P30 emits its S0/S1/S2 forensic snapshots unconditionally on the normal transfer path.**

The Build68 patch series shows:

1. The executor captures S0/S1 STOP snapshots while processing a normal transaction.
2. `lpss_log_stop_snapshot()` emits the snapshot and FIFO diagnostic through `cmn_err()` whenever the snapshot was sampled; it does not first determine whether the controller state is abnormal or the request failed.
3. `lpss_i2c_transfer()` calls the S0 and S1 logging helper after the executor, including for successful requests.
4. `lpss_prepare_target()` captures and unconditionally publishes the S2 retarget snapshot on the ordinary next-request path.

Consequently, a normal polling transaction can cause six kernel messages: S2 and S2_FIFO, S0 and S0_FIFO, S1 and S1_FIFO. This matches the large snapshot counts in the primary trace. This is a logging-policy defect; it is not evidence that P28 START_DET checks themselves are incorrect.

**Narrow P32 design for Technical Team Lead review (not yet implemented):**

- Keep all P30 snapshot captures and validity flags exactly as they are.
- Keep the P28 retarget/START_DET state machine and fail-closed decisions unchanged.
- For S0/S1 on a successful request, log only if a required register sample is invalid, INTR_STAT is nonzero, a RAW bit is enabled by INTR_MASK, ENABLE is off, STATUS is busy or TX FIFO is not empty, TXFLR/RXFLR are nonzero, or TX_ABRT_SOURCE is nonzero.
- For S0/S1 on a failed request, force publication of the captured S0/S1 snapshots even if their values individually look idle. This is necessary so a later stage failure cannot suppress useful snapshots from an otherwise normal STOP.
- For S2, publish every failed retarget and any incomplete/abnormal S2 sample. A RAW START_DET bit that is masked out, with INTR_STAT zero and idle/empty controller state, must not trigger a log by itself.
- Preserve the existing request ID in every emitted snapshot.
- Add source-level policy tests for normal success (including RAW `0x510` / MASK zero), each abnormal/invalid field, failed-request forced logging, and preservation of the executor failure logger.

No P32 patch has been committed. The source patch must be reconstructed and checked against a clean P1–P31 replay before it can be treated as apply-ready. The P32 digest or draft hunk offsets must not be copied from an unverified draft.

## Finding B — shutdown lifecycle

**Confirmed lifecycle gap; shutdown hang root cause is not yet proven.**

Pinned illumos source at the required kernel commit shows:

- `A_SHUTDOWN` goes through `mdboot()`; normal shutdown is not a mass `DDI_DETACH` pass.
- `mdboot()` freezes the device tree and invokes `quiesce_devices()`.
- `quiesce_one_device()` skips an attached driver whose `devo_quiesce` is `ddi_quiesce_not_needed`.
- Build68 `tp_iichid_dev_ops` registers `.devo_quiesce = ddi_quiesce_not_needed`.

Therefore the touchpad driver has no explicit normal-shutdown quiesce callback. This is a concrete lifecycle omission to address. It does **not**, by itself, prove this omission is the observed shutdown hang.

Additional risk identified in the driver/provider path:

- `tp_iichid_poll_stop()` disables polling and cancels its pending timeout, then waits without a deadline while `ti_poll_active` remains set.
- The active task performs a synchronous `tp_ihid_read_input()` and may run recovery/reset I²C work before clearing `ti_poll_active` and broadcasting `ti_cv`.
- The I²C adapter calls the tagged raw transfer API with a NULL transaction. The pinned i2cnex controller-lock path can sleep waiting for an existing transaction lock before the LPSS executor's bounded register-poll loop begins. Thus LPSS's finite register polling budget does not, by itself, bound time waiting for the nexus lock.

These are credible mechanisms for an undrained worker, but no supplied shutdown trace shows the worker stuck in the I²C lock, provider transaction, recovery path, or taskq destruction. No direct lock-owner/request-state evidence was supplied. The root cause of the hang remains unproven.

**Required next diagnostic/fix direction:**

1. Implement a driver `devo_quiesce` callback appropriate for the pinned illumos shutdown path.
2. Quiesce must atomically prevent new schedules, safely cancel/drain the timeout, and ensure the worker no longer references live state before shutdown continues.
3. Do not destroy the taskq, free buffers/client/soft-state, destroy locks/CVs, or perform DDI detach cleanup from quiesce.
4. Do not remove the wait or free state after a timeout while the worker may still be active.
5. Instrument only bounded lifecycle transitions/counters: quiesce entry/exit, timeout ID/pending state, worker active state, request-in-flight phase/ID, recovery state, and drain outcome. Do not log every poll.
6. Establish whether the worker can wait for an upstream i2cnex transaction lock indefinitely and define a safe shutdown interaction. Any nonblocking or timed-lock policy requires source/API review and regression tests.
7. Do not call shutdown fixed until a real owner shutdown test passes.

## Finding C — HID input pipeline

**Exact loss point is not localised from the supplied data.**

Confirmed source path:

1. `tp_ihid_read_input()` requests the descriptor's maximum input length (32 bytes in this device's latest diagnostics).
2. The first two bytes are decoded as a little-endian wire length. Zero means RESET ACK; otherwise the frame is rejected if the wire length is below two or exceeds the descriptor maximum. The payload is bytes after the two-byte length prefix.
3. `tp_iichid_input_report()` passes payload bytes to `tp_hmt_decode()`.
4. HMT requires the report ID to match the configured ID and the report length to equal the configured payload size plus the ID byte. It then extracts contact count, buttons, confidence/tip, Contact ID, X, and Y.
5. `tp_pointer_feed()` implements baseline-only first contact and Contact ID switch, produces relative X/Y only for subsequent samples of the same active Contact ID, and invalidates the baseline on lift.
6. `tp_vuid_map_event()` maps the pointer events to VUID locator and button events.
7. `tp_iichid_emit_event()` allocates a STREAMS message with `allocb()` and calls `putnext()`.

The pointer core's baseline/identity/lift logic is consistent with the stated MVP and is not a justified rewrite target based on current evidence.

Potential publication boundaries to instrument, not assumptions:
- `tp_iichid_publish_events()` silently returns if its read queue is unavailable/stream closed/detaching.
- X/Y calls ignore the boolean result from `tp_iichid_emit_event()`; an `allocb()` failure therefore has no current per-event counter.
- `consmslrput()` forwards lower `M_DATA` to its upper queue only when `upperqueue` is non-NULL; otherwise it frees the message. An existing `consms:mouse` node alone does not prove that the upper stream is open and consuming events.

The archive confirms sampled successful 32-byte I²C reads but does not contain raw report bytes, report IDs, wire lengths, HMT parser result codes, contact data, X/Y event counts, allocb results, or consms upper-queue state. Therefore it cannot establish whether reports are invalid at framing/HMT, valid but produce baseline-only events, lost during STREAMS publication, or dropped at the consms upper boundary.

**Next narrow step:** add low-volume counters for reads, RESET ACK, framing valid/invalid, report IDs, HMT accept/reject, active contacts, valid X/Y, pointer X/Y events, allocb failure, putnext publication, stream-open/read-queue state, and consms reachability/consumer state. Report counters on demand or at a bounded interval; never print raw reports on every poll. Use actual captured reports/source-level tests to localise the boundary before changing HMT/VUID.

## Regression and qualification status

No new host qualification was run in this audit. No source regression tests were executed. The known Build68 baseline provided by the owner remains host qualification 39/39 PASS for P1–P31; it is not evidence for any follow-up change.

No P32/P33/P34 patch was created or committed. No production build was started. No installer was generated. No physical owner acceptance was performed.

## Review requested from Technical Team Lead

1. Review the P32 conditional logging policy, especially the requirement to force S0/S1 snapshots when the overall request fails.
2. Decide the shutdown quiesce architecture and required nexus-lock strategy before implementation.
3. Approve the input instrumentation boundary/counters before any HMT/VUID change.
4. After approval, the executor should replay P1–P31 against the exact pinned illumos tree, implement append-only patches with tests, and run host qualification only. Production build remains blocked until written approval.

## Status matrix

| Status | Result |
|---|---|
| Build68 production package built | PASS (owner-supplied evidence) |
| Driver attach / HID initialization | PASS (latest owner diagnostics) |
| Input event delivery / physical cursor | NOT PROVEN / owner reports FAIL |
| LPSS logging root cause | CONFIRMED |
| Shutdown software lifecycle | GAP CONFIRMED; HANG ROOT CAUSE NOT PROVEN |
| Hardware acceptance | FAIL / not accepted by owner |
| Follow-up host qualification | NOT RUN |
| Follow-up production build | NOT AUTHORIZED / NOT RUN |
