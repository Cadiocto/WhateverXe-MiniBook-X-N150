#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "dw_i2c_exec.h"

/*
 * P1-P26 exact-target preflight compiles this harness before PATCH28 is applied.
 * PATCH28 adds the named bit definition; retain the confirmed DesignWare
 * STATUS.TFE bit value for the pre-PATCH28 baseline build.
 */
#ifndef DW_I2C_STATUS_TX_FIFO_EMPTY
#define DW_I2C_STATUS_TX_FIFO_EMPTY (1U << 2)
#endif

#define CHECK(expr, name) do { \
    if (!(expr)) { \
        (void) fprintf(stderr, "FAIL %s at %s:%d\n", name, __FILE__, __LINE__); \
        return (1); \
    } \
    (void) printf("PASS %s\n", name); \
} while (0)

#define EXPECT_REJECT(expr, expected, name) \
    CHECK((expr) == (expected), name)

typedef struct mock_hw {
    uint32_t rx[DW_I2C_REQ_MAX];
    uint16_t tx_fifo[DW_I2C_REQ_MAX];
    uint32_t tx_count;
    uint32_t tx_head;
    uint32_t tx_tail;
    uint32_t rx_count;
    uint32_t rx_head;
    uint32_t rx_generated;
    uint32_t data_cmd_writes;
    uint32_t stop_count;
    uint32_t restart_count;
    uint16_t last_command;
    uint16_t commands[DW_I2C_REQ_MAX];
    uint32_t command_count;
    uint32_t prepare_calls;
    uint32_t delay_calls;
    uint32_t abort_source;
    uint32_t short_rx_limit;
    int32_t fail_read_offset;
    int32_t fail_write_offset;
    bool fail_read;
    bool fail_write;
    bool abort_pending;
    bool stop_pending;
    bool bus_busy;
    bool prepare_failure;
} mock_hw_t;

static bool
mock_read32(void *arg, uint32_t offset, uint32_t *value)
{
    mock_hw_t *m = arg;

    if (value == NULL || (m->fail_read && offset == (uint32_t)m->fail_read_offset))
        return (false);
    if (offset == 0x34) {
        *value = m->abort_pending ? DW_I2C_INTR_TX_ABRT :
            (m->stop_pending ? DW_I2C_INTR_STOP_DET : 0);
    } else if (offset == 0x70) {
        *value = (m->bus_busy ? DW_I2C_STATUS_BUSY_MASK : 0) |
            (m->tx_count == 0 ? DW_I2C_STATUS_TX_FIFO_EMPTY : 0);
    } else if (offset == 0x74) {
        *value = m->tx_count;
    } else if (offset == 0x78) {
        *value = m->rx_count;
    } else if (offset == 0x10) {
        if (m->rx_count == 0)
            *value = 0;
        else {
            *value = m->rx[m->rx_head++ % DW_I2C_REQ_MAX];
            m->rx_count--;
        }
    } else if (offset == 0x80) {
        *value = m->abort_source;
    } else if (offset == 0x54) {
        m->abort_pending = false;
        *value = 0;
    } else if (offset == 0x60) {
        m->stop_pending = false;
        *value = 0;
    } else {
        *value = 0;
    }
    return (true);
}

static bool
mock_write32(void *arg, uint32_t offset, uint32_t value)
{
    mock_hw_t *m = arg;

    if (m->fail_write && offset == (uint32_t)m->fail_write_offset)
        return (false);
    if (offset != 0x10)
        return (true);

    m->data_cmd_writes++;
    m->last_command = (uint16_t)value;
    if ((value & (DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_RESTART)) ==
        (DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_RESTART))
        m->restart_count++;
    if ((value & DW_IC_DATA_CMD_STOP) != 0)
        m->stop_count++;
    if (m->command_count < DW_I2C_REQ_MAX)
        m->commands[m->command_count++] = (uint16_t)value;
    if (m->tx_count >= 32U || m->tx_count >= DW_I2C_REQ_MAX)
        return (false);
    m->tx_fifo[m->tx_tail] = (uint16_t)value;
    m->tx_tail = (m->tx_tail + 1U) % DW_I2C_REQ_MAX;
    m->tx_count++;
    return (true);
}

static int
mock_prepare(void *arg, dw_i2c_address_type_t type, uint16_t address)
{
    mock_hw_t *m = arg;
    (void)type;
    (void)address;
    m->prepare_calls++;
    return (m->prepare_failure ? -1 : 0);
}

static void
mock_delay(void *arg)
{
    mock_hw_t *m = arg;

    m->delay_calls++;
    /*
     * Advance the fake controller independently from DATA_CMD writes.
     * Each queued entry leaves TX FIFO only when the controller executes it.
     * STOP_DET is raised only when the STOP entry is executed, not when
     * the host merely enqueues that entry.
     */
    while (m->tx_count != 0) {
        uint16_t command = m->tx_fifo[m->tx_head];

        m->tx_head = (m->tx_head + 1U) % DW_I2C_REQ_MAX;
        m->tx_count--;
        m->bus_busy = true;
        if ((command & DW_IC_DATA_CMD_READ) != 0 &&
            m->rx_count < 32U &&
            m->rx_generated < m->short_rx_limit) {
            uint32_t tail = (m->rx_head + m->rx_count) % DW_I2C_REQ_MAX;
            m->rx[tail] = (uint32_t)(0x40U + m->rx_generated);
            m->rx_count++;
            m->rx_generated++;
        }
        if ((command & DW_IC_DATA_CMD_STOP) != 0) {
            m->stop_pending = true;
            m->bus_busy = false;
        }
    }
}

static void
init_config(dw_i2c_exec_config_t *cfg)
{
    (void) memset(cfg, 0, sizeof (*cfg));
    cfg->regs.con = 0x00;
    cfg->regs.tar = 0x04;
    cfg->regs.data_cmd = 0x10;
    cfg->regs.intr_stat = 0x2c;
    cfg->regs.intr_mask = 0x30;
    cfg->regs.raw_intr_stat = 0x34;
    cfg->regs.clr_tx_abrt = 0x54;
    cfg->regs.clr_stop_det = 0x60;
    cfg->regs.enable = 0x6c;
    cfg->regs.status = 0x70;
    cfg->regs.txflr = 0x74;
    cfg->regs.rxflr = 0x78;
    cfg->regs.tx_abrt_source = 0x80;
    cfg->regs.enable_status = 0x9c;
    cfg->tx_fifo_depth = 32;
    cfg->rx_fifo_depth = 32;
    cfg->poll_budget = 8;
    cfg->bar_size = 0x1000;
    cfg->max_write = DW_I2C_REQ_MAX;
    cfg->max_read = DW_I2C_TRANSFER_MAX;
}

static void
init_case(dw_i2c_exec_config_t *cfg, dw_i2c_exec_io_t *io,
    dw_i2c_exec_state_t *state, dw_i2c_message_t *msg, mock_hw_t *mock,
    uint8_t *write_data, uint16_t write_length,
    uint8_t *read_data, uint16_t read_length)
{
    (void) memset(mock, 0, sizeof (*mock));
    mock->short_rx_limit = DW_I2C_TRANSFER_MAX;
    mock->fail_read_offset = -1;
    mock->fail_write_offset = -1;
    init_config(cfg);
    io->arg = mock;
    io->read32 = mock_read32;
    io->write32 = mock_write32;
    io->prepare_target = mock_prepare;
    io->delay = mock_delay;
    dw_i2c_exec_state_init(state);
    msg->request_id = UINT64_C(0x800000000000002a);
    msg->address_type = DW_I2C_ADDR_7BIT;
    msg->address = 0x2c;
    msg->write_data = write_data;
    msg->write_length = write_length;
    msg->read_data = read_data;
    msg->read_length = read_length;
}

int
main(void)
{
    dw_i2c_exec_config_t cfg;
    dw_i2c_exec_io_t io;
    dw_i2c_exec_state_t state;
    dw_i2c_exec_result_t result;
    dw_i2c_message_t msg;
    mock_hw_t mock;
    uint8_t write_data[2] = { 0x00, 0x01 };
    uint8_t read_data[30] = { 0 };
    uint8_t too_big[DW_I2C_TRANSFER_MAX + 1U] = { 0 };
    uint8_t report_descriptor[686] = { 0 };

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    CHECK(cfg.max_write == 256 && cfg.max_read == DW_I2C_TRANSFER_MAX,
        "write-256-read-4096-config-accepted");
    CHECK(DW_I2C_TRANSFER_MAX == 4096U,
        "read-transfer-ceiling-is-4096");
    CHECK(4096U > DW_I2C_REQ_MAX,
        "global-api-limit-4096-independent-of-dw-limit");

    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_OK, "hid-descriptor-write2-read30");
    CHECK(result.request_id == msg.request_id,
        "executor-result-preserves-request-id");
    CHECK(result.commands_planned == 32 && result.commands_written == 32 &&
        mock.data_cmd_writes == 32, "planned-and-written-data-cmd-32");
    CHECK(result.bytes_received == 30 && mock.rx_generated == 30,
        "rx-bytes-30");
    CHECK(mock.prepare_calls == 1 && result.target_prepare_entered,
        "prepare-target-called-once");
    CHECK(result.restart_planned && result.stop_planned && result.stop_seen &&
        mock.commands[2] == (DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_RESTART) &&
        mock.commands[31] == (DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_STOP),
        "combined-read-restart-stop-planning-and-observation");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), report_descriptor,
        sizeof (report_descriptor));
    /*
     * The executor emits no more than one 32-entry TX FIFO window per
     * poll. A 688-command combined transfer therefore needs at least
     * 22 execute polls, unlike the 30-byte descriptor case above.
     */
    cfg.poll_budget = 64;
    mock.short_rx_limit = sizeof (report_descriptor);
    {
        dw_i2c_exec_error_t long_read_error;

        long_read_error = dw_i2c_exec_transfer(&cfg, &io, &state, &msg,
            &result);
        if (long_read_error != DW_I2C_EXEC_OK) {
            (void) fprintf(stderr,
                "HID_686_DIAG error=%u stage=%u reject=%u plan=%u "
                "polls=%u planned=%u attempted=%u written=%u bytes=%u "
                "rx_generated=%u stop=%u restart=%u\\n",
                (unsigned)long_read_error, (unsigned)result.stage,
                (unsigned)result.reject, (unsigned)result.plan_error,
                result.polls, result.commands_planned,
                result.commands_attempted, result.commands_written,
                result.bytes_received, mock.rx_generated,
                mock.stop_count, mock.restart_count);
        }
        CHECK(long_read_error == DW_I2C_EXEC_OK,
            "hid-report-descriptor-686-read");
    }
    CHECK(result.commands_planned == 688 && result.commands_written == 688 &&
        mock.data_cmd_writes == 688, "686-read-streams-through-bounded-fifo");
    CHECK(result.bytes_received == sizeof (report_descriptor) &&
        mock.rx_generated == sizeof (report_descriptor),
        "686-report-descriptor-bytes-received");
    CHECK(result.restart_planned && result.stop_planned && result.stop_seen &&
        mock.restart_count == 1 && mock.stop_count == 1 &&
        mock.last_command == (DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_STOP),
        "686-report-descriptor-one-combined-i2c-transaction");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.max_write = 4096;
    cfg.max_read = 4096;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_EINVAL && result.reject == DW_I2C_REJECT_MAX_WRITE_EXCESSIVE,
        "build39-config-4096-rejected-before-planner-or-mmio");
    CHECK(!result.planner_entered && !result.wait_idle_entered &&
        result.commands_written == 0, "build39-rejection-starts-no-transfer");

    init_case(&cfg, &io, &state, &msg, &mock,
        too_big, sizeof (too_big), NULL, 0);
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_EINVAL &&
        result.reject == DW_I2C_REJECT_WRITE_LENGTH_EXCESSIVE,
        "request-4096-rejected-by-executor");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.tx_fifo_depth = 0;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_EINVAL && result.reject == DW_I2C_REJECT_TX_FIFO_ZERO,
        "tx-fifo-zero-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.rx_fifo_depth = 0;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_RX_FIFO_ZERO, "rx-fifo-zero-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.tx_fifo_depth = 257;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_TX_FIFO_EXCESSIVE, "tx-fifo-excessive-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.rx_fifo_depth = 257;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_RX_FIFO_EXCESSIVE, "rx-fifo-excessive-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.poll_budget = 0;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_POLL_BUDGET_ZERO, "poll-budget-zero-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    io.read32 = NULL;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_READ_CALLBACK_MISSING, "missing-read-callback-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    io.write32 = NULL;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_WRITE_CALLBACK_MISSING, "missing-write-callback-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    io.prepare_target = NULL;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_TARGET_CALLBACK_MISSING, "missing-prepare-callback-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.max_write = 0;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_MAX_WRITE_ZERO, "max-write-zero-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.max_read = 0;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_MAX_READ_ZERO, "max-read-zero-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.max_read = DW_I2C_TRANSFER_MAX + 1U;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_MAX_READ_EXCESSIVE, "max-read-over-4096-rejected");

    init_case(&cfg, &io, &state, &msg, &mock,
        write_data, sizeof (write_data), read_data, sizeof (read_data));
    cfg.max_write = 4096;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_MAX_WRITE_EXCESSIVE, "max-write-4096-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 0, read_data, 0);
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_EMPTY_REQUEST, "empty-request-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 257, read_data, 0);
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_WRITE_LENGTH_EXCESSIVE, "write-length-257-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 0, too_big,
        DW_I2C_TRANSFER_MAX + 1U);
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_READ_LENGTH_EXCESSIVE, "read-length-over-4096-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, NULL, 2, read_data, 30);
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_WRITE_BUFFER_MISSING, "missing-write-buffer-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, NULL, 30);
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_READ_BUFFER_MISSING, "missing-read-buffer-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    msg.address_type = (dw_i2c_address_type_t)99;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_ADDRESS_TYPE_INVALID, "invalid-address-type-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    msg.address = 0x80;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_ADDRESS_RANGE, "seven-bit-address-range-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    cfg.regs.data_cmd = 0x11;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_REGISTER_UNALIGNED, "unaligned-register-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    cfg.regs.data_cmd = 0x1000;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_REGISTER_OUT_OF_RANGE, "register-out-of-bar-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    cfg.regs.raw_intr_stat = cfg.regs.data_cmd;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_REGISTER_OVERLAP, "overlapping-register-map-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    state.faulted = true;
    EXPECT_REJECT(dw_i2c_exec_validate_request(&cfg, &io, &state, &msg),
        DW_I2C_REJECT_STATE_FAULTED, "faulted-engine-rejected");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.abort_pending = true;
    mock.abort_source = DW_IC_TX_ABRT_7B_ADDR_NOACK;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_EADDR_NACK, "tx-abort-address-nack-classified");
    CHECK(result.abort_source_valid &&
        result.abort_source == DW_IC_TX_ABRT_7B_ADDR_NOACK &&
        result.stage == DW_I2C_STAGE_ABORT &&
        result.commands_written == 0,
        "tx-abort-source-captured-before-clear-no-data-command");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.abort_pending = true;
    mock.abort_source = DW_IC_TX_ABRT_TXDATA_NOACK;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_EDATA_NACK, "tx-abort-data-nack-classified");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.abort_pending = true;
    mock.abort_source = DW_IC_TX_ARB_LOST;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_EARB_LOST, "tx-abort-arbitration-loss-classified");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.fail_read = true;
    mock.fail_read_offset = 0x70;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_ECONTROLLER && result.failed_reg_offset_valid &&
        result.failed_reg_offset == 0x70,
        "status-mmio-read-failure-exact-register");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.fail_write = true;
    mock.fail_write_offset = 0x10;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_ECONTROLLER && result.failed_reg_offset_valid &&
        result.failed_reg_offset == 0x10 && result.commands_attempted == 1 &&
        result.commands_written == 0,
        "data-cmd-mmio-write-failure-accounted");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.bus_busy = true;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_EBUSY && result.stage == DW_I2C_STAGE_WAIT_IDLE_INITIAL &&
        result.wait_idle_initial_polls == cfg.poll_budget &&
        result.commands_written == 0,
        "initial-bus-busy-timeout-does-not-submit");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.prepare_failure = true;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_ECONTROLLER &&
        result.stage == DW_I2C_STAGE_PREPARE_TARGET &&
        result.target_prepare_entered && result.target_prepare_result == -1 &&
        result.commands_written == 0,
        "prepare-target-failure-is-distinct");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.short_rx_limit = 29;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_ETIMEOUT && result.bytes_received == 29 &&
        result.commands_written == 32 && result.stage == DW_I2C_STAGE_WAIT_STOP,
        "short-rx-read-timeout-reports-actual-byte-count");

    init_case(&cfg, &io, &state, &msg, &mock, write_data, 2, read_data, 30);
    mock.abort_pending = true;
    mock.abort_source = DW_IC_TX_ABRT_7B_ADDR_NOACK;
    mock.fail_read = true;
    mock.fail_read_offset = 0x80;
    CHECK(dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result) ==
        DW_I2C_EXEC_ECONTROLLER && result.stage == DW_I2C_STAGE_ABORT &&
        !result.abort_source_valid && result.failed_reg_offset_valid &&
        result.failed_reg_offset == 0x80,
        "tx-abort-snapshot-read-failure-is-explicit");

    return (0);
}
