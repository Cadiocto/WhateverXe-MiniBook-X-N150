# Production Build #39 — confirmed 4096/256 DesignWare rejection

Build #39: run `48544731559` (workflow `444050016`). The workflow concluded
success, but the installed driver did not read the first HID descriptor. The
owner-provided raw runtime error was:

```text
I2C_RAW_FAIL phase=write-restart-read addr=0x2c write=2 read=30 core=1 ctrl=2
```

The raw `ctrl=2` decoded to `I2C_CTRL_E_DRIVER`, not a proven NACK. Source
inspection established the configuration mismatch:

| Layer | Incorrect value in Build #39 |
|---|---:|
| Generic public `I2C_RAW_REQ_MAX` | 4096 |
| DesignWare `DW_I2C_REQ_MAX` | 256 |
| LPSS `LPSS_I2C_MAX_XFER` | 4096 |
| DesignWare `max_write` / `max_read` | 4096 |

The compatibility alias caused LPSS to supply 4096 to the DesignWare
`valid_request()` validator, which rejected the request because the executor
limit was 256. The rejection occurred before the normal transfer planner,
`wait_idle`, `prepare_target` and ordinary `DATA_CMD` command sequence. Recovery
may still have read or written MMIO registers; the confirmed statement is that
the normal I2C transfer command sequence had not begun. This was a driver
configuration defect, not evidence that the touchpad NACKed or was electrically
faulty.

PATCH 0025 fixes the single source of truth:

- `DW_I2C_REQ_MAX = 256`.
- `LPSS_I2C_MAX_XFER = DW_I2C_REQ_MAX`.
- `sc_exec_cfg.max_write/max_read = 256`.
- LPSS provider and public max read/write properties = 256.
- Global `I2C_RAW_REQ_MAX = 4096` remains unchanged.
- The read-only compatibility helper rejects any inconsistent source; it does
  not repair it after patch replay.

The DesignWare C harness includes negative controls that reintroduce a 4096
executor limit and verify that the Build #39 regression is detected. Full
OpenIndiana Build #40 remains the separate production acceptance test.

## Final PATCH 0025 integration state

The canonical release series is now 0001–0025. Final PATCH 0025 SHA-256 is
`5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345`; the
25-entry manifest SHA-256 is
`7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`. The
patch keeps the generic `I2C_RAW_REQ_MAX=4096` while bounding DesignWare and
LPSS request sizes, both read and write, to 256. It also retains the legacy
40-byte `i2c_raw_req_t` layout and carries request IDs separately through
Provider ABI V2. Error completion treats `i2c_error` and `i2c_ctrl` as
independent required success domains; LPSS recovery retains the original
transfer result. The subsequent LPSS locking correction captures software
diagnostic state while holding `sc_mutex` and logs only from a local snapshot
after unlock. The current local host preflight replays all 25 patches and
passes the 25-command regression gate set; it is not the Build #40 nightly
result and does not establish physical touchpad operation.


## Production acceptance shell guard — 12 December 2026

The production runner now sources `build/production-acceptance.ksh`. Its
`production_capture_nightly()` function temporarily disables errexit only for
the nightly command, captures `$?` immediately, restores `set -e`, and returns
control with `PRODUCTION_NIGHTLY_RC` preserved. The final
`production_require_nightly_success()` gate makes every non-zero nightly result
fatal even if module and package evidence was collected.

`tests/test-production-build-failclosed.py` executes the same helper in
controlled shell processes. The success control exits 0; nightly exit 27,
packaging exit 31, module verification failure, and ZIP re-extraction failure
(exit 33) each fail closed. These are host shell-control tests, not evidence
that an OpenIndiana nightly has run. The latest local host preflight is 25
commands, all exit 0; Build #40 is still NOT RUN.
