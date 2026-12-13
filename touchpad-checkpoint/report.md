# Build65 RXFLR candidate report

## Result
- Root cause CONFIRMED: asynchronous RX data can arrive between two RXFLR snapshots in dw_i2c_exec_transfer(). The first snapshot is reconciled with the planner and drained; the second fresh hardware RXFLR value is passed to dw_i2c_plan_fill() without reconciling newly arrived bytes.
- Exact planner guard: dw_i2c_plan_fill(), dw_i2c_plan.c around lines 79–82: rx_fifo_level + plan->read_pending > plan->rx_fifo_depth.
- Pre-fix deterministic result: 69 commands issued, 7 consumed, TXFLR=62, 3 bytes accounted/drained, one newly arrived byte RXFLR=1, inferred read_pending=64; 1+64=65 > depth64; error 9 / plan_error13 = DW_I2C_PLAN_FIFO_STATE_INVALID.
- Candidate: remove the second RXFLR snapshot; bytes arriving after the reconciled snapshot remain in hardware until the next poll. File: dw_i2c_exec.c only. Planner unchanged.
- 686 candidate: 688 commands, 686/686 bytes, one repeated START, final STOP only on command 687, 91 polls in race schedule. Regular 686 boundary: 89 polls; distinct schedule. All bytes/order and full command checksum pass.
- Boundary candidate PASS: 30/32 commands/7 polls; 255/257/36; 256/258/36; 257/259/36; 686/688/89; 4096/4098/516. Final TX/RX queues empty; 64-entry capacity enforced, no overflow/underflow. Peak instantaneous occupancy was not emitted separately.
- Exact pinned source preflight: replay 0001–0026 PASS, immutable commit/tree preserved, 33 host gates PASS / 0 failures.
- P25/P26, canonical manifest, ABI 40-byte layout, V0/V1/V2, tagged mapfile export and error propagation were not modified. Those full checks were run on the baseline P26 tree, not re-run with candidate applied.

## Four-byte STOP timeout
Runtime source flow strongly suggests the 4-byte cleanup write is HID SET_POWER OFF: tp_iichid_attach invokes cleanup when prepare/report descriptor fetch fails; cleanup calls tp_iichid_power_off; tp_ihid_set_power(..., 0) builds a 4-byte command. The actual wire bytes/opcode are not logged, so this is a source-control-flow inference only. Recovery logs ready=1, but post-recovery TX/RX FIFO/interrupt quiescence is not captured. The candidate does not prove or fix STOP timeout. Dedicated pre/post test NOT RUN.

## Production build failures
Builds #53–61 failed P26 exact-target patch context checks in intel_lpss_i2c.c (various line offsets ~506, 508, 613, 821, 823, 964, 965; hunk #5/#9 rejects). #62 replay passed but the DW harness lacked the expected long-read source contract and its negative-control test then failed an expected diagnostic assertion. #63 failed stale preflight hash expectations (manifest and P26 SHA values mismatched live files). #64 replay passed but old idealized DW harness failed 686-byte read; negative-control test then failed because it expected the 4096-mutant error string that did not occur. All are pre-Build65 host preflight failures, not OpenIndiana VM/SSH/harvest failures. Build #65 passed. No production run after #65.

## NOT RUN
- Candidate PATCH27 git apply --check against the full post-P26 tree; full canonical replay 0001–0027.
- Candidate-specific V0/V1/V2/ABI/mapfile/provider/LPSS/i2c error propagation regression.
- Full candidate fault-injection matrix (TX_ABRT, MMIO failures, short read, recovery, stale IRQ).
- 4-byte missing-STOP cleanup write reproduction after candidate.
- Candidate installer/install/uninstall/rollback execution.
- Physical report descriptor fetch, HID attach, cursor and button test.
