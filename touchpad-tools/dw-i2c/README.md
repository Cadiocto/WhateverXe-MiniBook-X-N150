# DesignWare I2C command planner (P0 groundwork)

This component plans words for the Synopsys DesignWare `DW_IC_DATA_CMD`
register. It is deliberately separated from MMIO and DDI so that FIFO and
repeated-start behavior can be tested without touching the laptop controller.
It is not a controller driver and must not be used to access I2C3 directly.

## illumos provider contract

The required illumos I2C API is pinned to
`illumos-gate@c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` (tree
`9d4100ed5e07833d4ccabb21341749c11dbfb6ee`):

- `sys/i2c/controller.h` requires the I2C controller provider callbacks,
  including `i2c_io_i2c_f` for `I2C_CTRL_TYPE_I2C`.
- `sys/i2c/i2c.h` defines `i2c_req_t`, `I2C_REQ_MAX` (256 bytes per direction),
  7-bit/10-bit address types, and the request polling flag.
- For `I2C_CTRL_TYPE_I2C`, the target revision's
  `i2c_ctrl_register()` validation requires `i2c_io_i2c_f`; registration
  fails if this callback is absent. There is no SMBus fallback for an I2C
  provider. The LPSS driver must implement the native I2C callback directly.
- Provider registration also requires `i2c_port_name_f`,
  `i2c_prop_info_f`, `i2c_prop_get_f`, `I2C_PROP_MAX_READ` and
  `I2C_PROP_MAX_WRITE` properties, and module bus ops initialized through
  `i2c_ctrl_mod_init()`/`i2c_ctrl_mod_fini()`.

## Planner behavior

`dw_i2c_plan_init()` validates address type/range, request lengths and FIFO
configuration. The caller passes the `i2c_req_t` address/data/lengths and the
RX FIFO depth discovered from `COMP_PARAM_1`.

`dw_i2c_plan_fill()` emits no more than the current TX FIFO free slots and
caller output capacity. It generates:

- write bytes as ordinary DATA_CMD words;
- RESTART on the first read command after a write phase;
- no RESTART for read-only requests;
- STOP only on the final command of the complete request;
- read commands only while the RX FIFO has room, accounting for both bytes
  already present (`RXFLR`) and read commands issued but not yet received.

The caller must call `dw_i2c_plan_rx_arrived()` for read commands observed in
RX FIFO, and `dw_i2c_plan_rx_consumed()` after copying those bytes into
`i2c_req_t.ir_rdata`. `dw_i2c_plan_data_complete()` means all commands have
been issued and all read data drained; the real controller layer must still
wait for `STOP_DET` and handle TX abort / bus errors before calling
`i2c_ctrl_io_success()`.

`dw_i2c_abort_decode()` converts the `TX_ABRT_SOURCE` bitfield to a generic
error class that the provider maps to the pinned illumos `I2C_CTRL_E_*`
values. It differentiates address NACK, data NACK, unexpected ACK,
arbitration loss and controller/driver faults. Unknown or empty abort sources
fail closed as internal controller errors.

Address programming (`DW_IC_TAR`), 10-bit mode in `DW_IC_CON`, controller
enable/disable, clock counts (`SSCN`/`FMCN`), LPSS reset/power sequencing,
interrupt registration and stop/abort recovery are intentionally outside this
pure planner. No controller register is read or written here.

## Deterministic host tests

```sh
cc -std=c99 -Wall -Wextra -Werror -pedantic -I. dw_i2c_plan.c test_dw_i2c_plan.c -o /tmp/test_dw_i2c_plan
/tmp/test_dw_i2c_plan
python3 test-dw-i2c-plan.py
```

The Python harness compiles the baseline and three deliberately broken
mutations. It requires the baseline tests to pass and the missing RESTART,
missing STOP, missing RX FIFO back-pressure, data-NACK misclassification and
arbitration-loss misclassification mutations to fail. These are host tests;
they are not an OpenIndiana guest build or physical I2C test.
