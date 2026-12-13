#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

#include "dw_i2c_exec.h"

#define TX_FIFO_DEPTH 64U
#define RX_FIFO_DEPTH 64U
#define REPORT_LENGTH 686U
#define EXEC_POLL_BUDGET 256U

#define CHECK(expr, label) do { \
	if (!(expr)) { \
		(void) fprintf(stderr, "FAIL %s at %s:%d\n", label, \
		    __FILE__, __LINE__); \
		return (1); \
	} \
	(void) printf("PASS %s\n", label); \
} while (0)

typedef struct mock_hw {
	uint16_t tx_fifo[TX_FIFO_DEPTH];
	uint32_t tx_head;
	uint32_t tx_level;
	uint8_t rx_fifo[RX_FIFO_DEPTH];
	uint32_t rx_head;
	uint32_t rx_level;
	uint32_t deferred_rx;
	uint32_t tx_enqueued;
	uint32_t tx_consumed;
	uint32_t rx_generated;
	uint32_t rx_drained;
	uint32_t read_commands_enqueued;
	uint32_t read_commands_executed;
	uint32_t write_commands_enqueued;
	uint32_t restart_count;
	uint32_t stop_count;
	uint32_t stop_executed;
	uint32_t restart_position;
	uint32_t stop_position;
	uint32_t command_count;
	uint32_t prepare_calls;
	uint32_t delay_calls;
	uint32_t rxflr_reads;
	uint32_t tx_overflow;
	uint32_t rx_overflow;
	uint32_t rx_underflow;
	uint32_t late_rx_injected;
	uint32_t abort_source;
	bool race_mode;
	bool abort_pending;
	bool stop_pending;
	uint8_t first_write[2];
	uint64_t command_hash;
} mock_hw_t;

static uint8_t
report_byte(uint32_t index)
{
	return ((uint8_t)(0x40U + (index * 37U)));
}

static uint64_t
hash_command(uint64_t hash, uint16_t command)
{
	hash ^= (uint8_t)(command & 0xffU);
	hash *= UINT64_C(1099511628211);
	hash ^= (uint8_t)(command >> 8);
	hash *= UINT64_C(1099511628211);
	return (hash);
}

static bool
rx_push(mock_hw_t *m)
{
	uint32_t tail;

	if (m->rx_level >= RX_FIFO_DEPTH) {
		m->rx_overflow++;
		return (false);
	}
	tail = (m->rx_head + m->rx_level) % RX_FIFO_DEPTH;
	m->rx_fifo[tail] = report_byte(m->rx_generated);
	m->rx_generated++;
	m->rx_level++;
	return (true);
}

static void
release_deferred_rx(mock_hw_t *m, uint32_t count)
{
	while (count != 0 && m->deferred_rx != 0) {
		if (!rx_push(m))
			return;
		m->deferred_rx--;
		count--;
	}
}

/*
 * This is the controller-side progress engine, intentionally separate from
 * DATA_CMD writes. A command enters the bounded TX FIFO first and is executed
 * only when a later progress step consumes it.
 */
static void
controller_step(mock_hw_t *m, uint32_t budget)
{
	uint32_t done = 0;

	while (done < budget && m->tx_level != 0) {
		uint16_t command = m->tx_fifo[m->tx_head];

		/* A READ cannot execute while the finite RX FIFO is full. */
		if ((command & DW_IC_DATA_CMD_READ) != 0 &&
		    m->rx_level >= RX_FIFO_DEPTH)
			break;

		m->tx_head = (m->tx_head + 1U) % TX_FIFO_DEPTH;
		m->tx_level--;
		m->tx_consumed++;
		done++;

		if ((command & DW_IC_DATA_CMD_READ) != 0) {
			m->read_commands_executed++;
			/*
			 * Hold two early read completions. The first is released
			 * from the TXFLR callback below, exactly between the
			 * executor's two RXFLR snapshots. The second is released
			 * by a later controller-progress step.
			 */
			if (!m->race_mode || m->read_commands_executed <= 3U) {
				(void) rx_push(m);
			} else if (m->read_commands_executed <= 5U) {
				m->deferred_rx++;
			} else {
				(void) rx_push(m);
			}
		}

		if ((command & DW_IC_DATA_CMD_STOP) != 0) {
			m->stop_executed++;
			m->stop_pending = true;
		}
	}
}

static bool
mock_read32(void *arg, uint32_t offset, uint32_t *value)
{
	mock_hw_t *m = arg;

	if (value == NULL)
		return (false);

	switch (offset) {
	case 0x34: /* IC_RAW_INTR_STAT */
		*value = (m->abort_pending ? DW_I2C_INTR_TX_ABRT : 0U) |
		    (m->stop_pending ? DW_I2C_INTR_STOP_DET : 0U);
		return (true);
	case 0x70: /* IC_STATUS */
		*value = m->stop_executed != 0 ? 0U :
		    (m->tx_enqueued != 0 ? DW_I2C_STATUS_BUSY_MASK : 0U);
		return (true);
	case 0x74: /* IC_TXFLR */
		/*
		 * Runtime-schedule injection: this completion becomes visible
		 * after the first RXFLR sample was handled and before the
		 * executor's second RXFLR sample. It does not change TXFLR.
		 */
		if (m->race_mode && m->delay_calls >= 2U &&
		    !m->late_rx_injected && m->deferred_rx != 0) {
			release_deferred_rx(m, 1U);
			m->late_rx_injected = 1U;
		}
		*value = m->tx_level;
		return (true);
	case 0x78: /* IC_RXFLR */
		m->rxflr_reads++;
		*value = m->rx_level;
		return (true);
	case 0x10: /* IC_DATA_CMD read side: drain RX FIFO */
		if (m->rx_level == 0) {
			m->rx_underflow++;
			return (false);
		}
		*value = m->rx_fifo[m->rx_head];
		m->rx_head = (m->rx_head + 1U) % RX_FIFO_DEPTH;
		m->rx_level--;
		m->rx_drained++;
		return (true);
	case 0x80: /* IC_TX_ABRT_SOURCE */
		*value = m->abort_source;
		return (true);
	case 0x54: /* IC_CLR_TX_ABRT */
		m->abort_pending = false;
		*value = 0;
		return (true);
	case 0x60: /* IC_CLR_STOP_DET */
		m->stop_pending = false;
		*value = 0;
		return (true);
	default:
		*value = 0;
		return (true);
	}
}

static bool
mock_write32(void *arg, uint32_t offset, uint32_t value)
{
	mock_hw_t *m = arg;
	uint16_t command;

	if (offset != 0x10) /* IC_DATA_CMD */
		return (true);

	if (m->tx_level >= TX_FIFO_DEPTH) {
		m->tx_overflow++;
		return (false);
	}

	command = (uint16_t)value;
	m->tx_fifo[(m->tx_head + m->tx_level) % TX_FIFO_DEPTH] = command;
	m->tx_level++;
	m->tx_enqueued++;
	m->command_hash = hash_command(m->command_hash, command);

	if ((command & DW_IC_DATA_CMD_READ) != 0) {
		if ((command & DW_IC_DATA_CMD_RESTART) != 0) {
			m->restart_count++;
			m->restart_position = m->command_count;
		}
		if ((command & DW_IC_DATA_CMD_STOP) != 0) {
			m->stop_count++;
			m->stop_position = m->command_count;
		}
		m->read_commands_enqueued++;
	} else {
		if (m->write_commands_enqueued < 2U)
			m->first_write[m->write_commands_enqueued] =
			    (uint8_t)(command & DW_IC_DATA_CMD_DATA_MASK);
		m->write_commands_enqueued++;
	}
	m->command_count++;
	return (true);
}

static int
mock_prepare(void *arg, dw_i2c_address_type_t type, uint16_t address)
{
	mock_hw_t *m = arg;

	m->prepare_calls++;
	return (type == DW_I2C_ADDR_7BIT && address == 0x2c ? 0 : -1);
}

static void
mock_delay(void *arg)
{
	mock_hw_t *m = arg;

	m->delay_calls++;
	if (!m->race_mode) {
		controller_step(m, 8U);
		return;
	}
	if (m->delay_calls == 1U) {
		/* Two pointer bytes + five READ commands consumed. */
		controller_step(m, 7U);
	} else if (m->delay_calls == 2U) {
		/* Freeze progress to preserve the captured backpressure window. */
		return;
	} else {
		release_deferred_rx(m, UINT32_MAX);
		controller_step(m, 8U);
	}
}

static void
init_case(dw_i2c_exec_config_t *cfg, dw_i2c_exec_io_t *io,
    dw_i2c_exec_state_t *state, dw_i2c_message_t *msg, mock_hw_t *mock,
	const uint8_t *write_data, uint8_t *read_data,
	uint16_t read_length)
{
	(void) memset(mock, 0, sizeof (*mock));
	mock->race_mode = true;
	mock->command_hash = UINT64_C(1469598103934665603);

	(void) memset(cfg, 0, sizeof (*cfg));
	cfg->regs.data_cmd = 0x10;
	cfg->regs.raw_intr_stat = 0x34;
	cfg->regs.status = 0x70;
	cfg->regs.txflr = 0x74;
	cfg->regs.rxflr = 0x78;
	cfg->regs.tx_abrt_source = 0x80;
	cfg->regs.clr_tx_abrt = 0x54;
	cfg->regs.clr_stop_det = 0x60;
	cfg->tx_fifo_depth = TX_FIFO_DEPTH;
	cfg->rx_fifo_depth = RX_FIFO_DEPTH;
	cfg->poll_budget = EXEC_POLL_BUDGET;
	cfg->bar_size = 0x1000;
	cfg->max_write = DW_I2C_REQ_MAX;
	cfg->max_read = DW_I2C_TRANSFER_MAX;

	io->arg = mock;
	io->read32 = mock_read32;
	io->write32 = mock_write32;
	io->prepare_target = mock_prepare;
	io->delay = mock_delay;
	dw_i2c_exec_state_init(state);

	(void) memset(msg, 0, sizeof (*msg));
	msg->request_id = UINT64_C(0x8000000000000065);
	msg->address_type = DW_I2C_ADDR_7BIT;
	msg->address = 0x2c;
	msg->write_data = write_data;
	msg->write_length = 2;
	msg->read_data = read_data;
	msg->read_length = read_length;
}

#ifdef DW_EXPECT_FIXED
static uint64_t
expected_command_hash(uint32_t read_length)
{
	uint64_t hash = UINT64_C(1469598103934665603);
	uint32_t i;

	hash = hash_command(hash, 0x00);
	hash = hash_command(hash, 0x01);
	for (i = 0; i < read_length; i++) {
		uint16_t command = DW_IC_DATA_CMD_READ;

		if (i == 0)
			command |= DW_IC_DATA_CMD_RESTART;
		if (i + 1U == read_length)
			command |= DW_IC_DATA_CMD_STOP;
		hash = hash_command(hash, command);
	}
	return (hash);
}
#endif


#ifdef DW_EXPECT_FIXED
static int
run_positive_length(uint16_t read_length)
{
	dw_i2c_exec_config_t cfg;
	dw_i2c_exec_io_t io;
	dw_i2c_exec_state_t state;
	dw_i2c_exec_result_t result;
	dw_i2c_message_t msg;
	mock_hw_t mock;
	const uint8_t write_data[2] = { 0x00, 0x01 };
	uint8_t *read_data;
	uint32_t i;
	uint32_t expected_commands = (uint32_t)read_length + 2U;
	uint32_t poll_bound = (expected_commands + 7U) / 8U + 32U;
	dw_i2c_exec_error_t error;

	read_data = calloc(read_length, sizeof (*read_data));
	if (read_data == NULL) {
		(void) fprintf(stderr, "FAIL boundary-%u-allocation\n",
		    (unsigned)read_length);
		return (1);
	}

	init_case(&cfg, &io, &state, &msg, &mock, write_data, read_data,
	    read_length);
	mock.race_mode = false;
	cfg.poll_budget = poll_bound;
	error = dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result);
	if (error != DW_I2C_EXEC_OK) {
		(void) fprintf(stderr,
		    "FAIL boundary-%u error=%u stage=%u plan=%u polls=%u "
		    "commands=%u/%u tx=%u rx=%u/%u\n",
		    (unsigned)read_length, (unsigned)error,
		    (unsigned)result.stage, (unsigned)result.plan_error,
		    result.polls, result.commands_written, expected_commands,
		    mock.tx_level, mock.rx_drained, mock.rx_generated);
		free(read_data);
		return (1);
	}
	if (result.commands_planned != expected_commands ||
	    result.commands_attempted != expected_commands ||
	    result.commands_written != expected_commands ||
	    mock.tx_enqueued != expected_commands) {
		(void) fprintf(stderr,
		    "FAIL boundary-%u command-count planned=%u attempted=%u "
		    "written=%u enqueued=%u expected=%u\n",
		    (unsigned)read_length, result.commands_planned,
		    result.commands_attempted, result.commands_written,
		    mock.tx_enqueued, expected_commands);
		free(read_data);
		return (1);
	}
	if (result.bytes_received != read_length ||
	    mock.rx_generated != read_length ||
	    mock.rx_drained != read_length || mock.rx_level != 0U) {
		(void) fprintf(stderr,
		    "FAIL boundary-%u rx-count result=%u generated=%u "
		    "drained=%u level=%u\n",
		    (unsigned)read_length, result.bytes_received,
		    mock.rx_generated, mock.rx_drained, mock.rx_level);
		free(read_data);
		return (1);
	}
	if (mock.write_commands_enqueued != 2U ||
	    mock.first_write[0] != 0x00 || mock.first_write[1] != 0x01 ||
	    mock.read_commands_enqueued != read_length) {
		(void) fprintf(stderr, "FAIL boundary-%u command-shape\n",
		    (unsigned)read_length);
		free(read_data);
		return (1);
	}
	if (mock.restart_count != 1U || mock.restart_position != 2U ||
	    mock.stop_count != 1U ||
	    mock.stop_position != expected_commands - 1U ||
	    mock.stop_executed != 1U || !result.stop_seen) {
		(void) fprintf(stderr,
		    "FAIL boundary-%u start-stop restart=%u@%u stop=%u@%u "
		    "executed=%u seen=%u\n",
		    (unsigned)read_length, mock.restart_count,
		    mock.restart_position, mock.stop_count, mock.stop_position,
		    mock.stop_executed, result.stop_seen);
		free(read_data);
		return (1);
	}
	if (mock.command_hash != expected_command_hash(read_length)) {
		(void) fprintf(stderr, "FAIL boundary-%u command-checksum\n",
		    (unsigned)read_length);
		free(read_data);
		return (1);
	}
	for (i = 0; i < read_length; i++) {
		if (read_data[i] != report_byte(i)) {
			(void) fprintf(stderr,
			    "FAIL boundary-%u data index=%u got=0x%02x "
			    "expected=0x%02x\n", (unsigned)read_length, i,
			    read_data[i], report_byte(i));
			free(read_data);
			return (1);
		}
	}
	if (mock.tx_enqueued != mock.tx_consumed || mock.tx_level != 0U ||
	    mock.tx_overflow != 0U || mock.rx_overflow != 0U ||
	    mock.rx_underflow != 0U || result.polls >= cfg.poll_budget) {
		(void) fprintf(stderr,
		    "FAIL boundary-%u fifo tx=%u/%u level=%u overflow=%u "
		    "rx_overflow=%u underflow=%u polls=%u bound=%u\n",
		    (unsigned)read_length, mock.tx_consumed, mock.tx_enqueued,
		    mock.tx_level, mock.tx_overflow, mock.rx_overflow,
		    mock.rx_underflow, result.polls, cfg.poll_budget);
		free(read_data);
		return (1);
	}

	(void) printf("PASS boundary-read-%u commands=%u polls=%u\n",
	    (unsigned)read_length, expected_commands, result.polls);
	free(read_data);
	return (0);
}
#endif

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
	uint8_t read_data[REPORT_LENGTH];
	dw_i2c_exec_error_t error;
#ifdef DW_EXPECT_FIXED
	uint32_t i;
#endif

	(void) memset(read_data, 0, sizeof (read_data));
	init_case(&cfg, &io, &state, &msg, &mock, write_data, read_data,
	    REPORT_LENGTH);
	error = dw_i2c_exec_transfer(&cfg, &io, &state, &msg, &result);

#ifdef DW_EXPECT_FIXED
	CHECK(error == DW_I2C_EXEC_OK, "686-byte-transfer-completes-after-fix");
	CHECK(result.commands_planned == 688U &&
	    result.commands_attempted == 688U &&
	    result.commands_written == 688U &&
	    mock.tx_enqueued == 688U,
	    "all-688-data-cmd-words-enqueued");
	CHECK(mock.write_commands_enqueued == 2U &&
	    mock.first_write[0] == 0x00 && mock.first_write[1] == 0x01 &&
	    mock.read_commands_enqueued == REPORT_LENGTH,
	    "two-register-bytes-followed-by-686-read-commands");
	CHECK(mock.restart_count == 1U && mock.restart_position == 2U,
	    "one-repeated-start-on-first-read-command");
	CHECK(mock.stop_count == 1U && mock.stop_position == 687U &&
	    mock.stop_executed == 1U && result.stop_seen,
	    "one-final-stop-only-on-last-read-command");
	CHECK(mock.command_hash == expected_command_hash(REPORT_LENGTH),
	    "full-688-command-stream-checksum-matches");
	CHECK(result.bytes_received == REPORT_LENGTH &&
	    mock.rx_generated == REPORT_LENGTH &&
	    mock.rx_drained == REPORT_LENGTH && mock.rx_level == 0U,
	    "all-686-rx-bytes-generated-and-drained-once");
	for (i = 0; i < REPORT_LENGTH; i++) {
		if (read_data[i] != report_byte(i)) {
			(void) fprintf(stderr,
			    "FAIL rx-data-order index=%u got=0x%02x expected=0x%02x\n",
			    i, read_data[i], report_byte(i));
			return (1);
		}
	}
	(void) printf("PASS rx-data-pattern-and-order-686\n");
	CHECK(mock.tx_enqueued == mock.tx_consumed && mock.tx_level == 0U,
	    "tx-queue-fully-consumed");
	CHECK(mock.tx_overflow == 0U && mock.rx_overflow == 0U &&
	    mock.rx_underflow == 0U,
	    "no-tx-rx-overflow-or-underflow");
	CHECK(mock.prepare_calls == 1U && result.polls < EXEC_POLL_BUDGET,
	    "prepare-once-and-terminates-within-budget");
	(void) printf("FIXED_RESULT polls=%u delays=%u tx=%u/%u rx=%u/%u "
	    "restart=%u stop=%u command_hash=%016llx\n",
	    result.polls, mock.delay_calls, mock.tx_consumed, mock.tx_enqueued,
	    mock.rx_drained, mock.rx_generated, mock.restart_count,
	    mock.stop_count, (unsigned long long)mock.command_hash);
	if (run_positive_length(30U) != 0 ||
	    run_positive_length(255U) != 0 ||
	    run_positive_length(256U) != 0 ||
	    run_positive_length(257U) != 0 ||
	    run_positive_length(686U) != 0 ||
	    run_positive_length(4096U) != 0)
		return (1);
#else
	CHECK(error == DW_I2C_EXEC_EPROTO,
	    "captured-race-is-rejected-before-fix");
	CHECK(result.plan_error == DW_I2C_PLAN_FIFO_STATE_INVALID,
	    "rejection-is-specific-fifo-state-invariant");
	CHECK(result.commands_planned == 69U &&
	    result.commands_attempted == 69U &&
	    result.commands_written == 69U && mock.tx_enqueued == 69U,
	    "captured-69-command-window-reproduced");
	CHECK(result.bytes_received == 3U &&
	    mock.rx_generated == 4U && mock.rx_drained == 3U &&
	    mock.rx_level == 1U,
	    "captured-three-drained-plus-one-late-rx-byte");
	CHECK(mock.tx_consumed == 7U && mock.tx_level == 62U &&
	    result.last_txflr == 62U && result.last_rxflr == 1U,
	    "captured-txflr62-rxflr1-state-reproduced");
	CHECK((result.commands_written - 2U - result.bytes_received) == 64U,
	    "planner-read-pending-inferred-as-64");
	CHECK(1U + (result.commands_written - 2U - result.bytes_received) >
	    RX_FIFO_DEPTH,
	    "double-snapshot-accounting-would-exceed-rx-depth");
	CHECK(!result.stop_planned && !result.stop_seen &&
	    mock.stop_count == 0U,
	    "stop-not-yet-planned-because-only-67-of-686-reads-issued");
	CHECK(mock.tx_overflow == 0U && mock.rx_overflow == 0U &&
	    mock.rx_underflow == 0U,
	    "captured-reproduction-has-no-mock-fifo-overflow");
	(void) printf("CAPTURED_FAILURE error=%u plan_error=%u polls=%u "
	    "commands=%u tx_consumed=%u tx_level=%u rx_generated=%u "
	    "rx_drained=%u rx_level=%u read_pending_inferred=64 "
	    "second_snapshot_plus_pending=65 fifo_depth=64 stop_planned=0\n",
	    (unsigned)error, (unsigned)result.plan_error, result.polls,
	    mock.tx_enqueued, mock.tx_consumed, mock.tx_level,
	    mock.rx_generated, mock.rx_drained, mock.rx_level);
#endif
	return (0);
}
