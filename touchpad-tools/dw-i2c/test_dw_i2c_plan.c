#include "dw_i2c_plan.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static void
expect(const uint16_t *commands, size_t count, size_t index, uint16_t value)
{
	assert(index < count);
	assert(commands[index] == value);
}

static void
test_write_only_fifo_batches_and_stop(void)
{
	dw_i2c_plan_t plan;
	const uint8_t data[] = { 0x10, 0x20, 0x30 };
	uint16_t commands[4];
	size_t count;

	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c, data, 3, 0,
	    4) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_fill(&plan, 2, 0, commands, 4, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 2);
	expect(commands, count, 0, 0x10);
	expect(commands, count, 1, 0x20);
	assert(!dw_i2c_plan_data_complete(&plan));

	assert(dw_i2c_plan_fill(&plan, 2, 0, commands, 4, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 1);
	expect(commands, count, 0, 0x30 | DW_IC_DATA_CMD_STOP);
	assert(dw_i2c_plan_data_complete(&plan));
}

static void
test_combined_write_read_restarts_and_throttles_rx_fifo(void)
{
	dw_i2c_plan_t plan;
	const uint8_t data[] = { 0xa0, 0xa1, 0xa2 };
	uint16_t commands[8];
	size_t count;

	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c, data, 3, 4,
	    2) == DW_I2C_PLAN_OK);

	/* Three writes and two read requests fit the available FIFO budgets. */
	assert(dw_i2c_plan_fill(&plan, 8, 0, commands, 8, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 5);
	expect(commands, count, 0, 0xa0);
	expect(commands, count, 1, 0xa1);
	expect(commands, count, 2, 0xa2);
	expect(commands, count, 3,
	    DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_RESTART);
	expect(commands, count, 4, DW_IC_DATA_CMD_READ);
	assert(plan.read_pending == 2);

	/* RX FIFO full: no further read command may be issued. */
	assert(dw_i2c_plan_rx_arrived(&plan, 2) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_fill(&plan, 8, 2, commands, 8, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 0);

	/* Drain the two bytes, then the remaining two reads can be submitted. */
	assert(dw_i2c_plan_rx_consumed(&plan, 2) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_fill(&plan, 8, 0, commands, 8, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 2);
	expect(commands, count, 0, DW_IC_DATA_CMD_READ);
	expect(commands, count, 1, DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_STOP);
	assert(plan.read_pending == 2);

	assert(dw_i2c_plan_rx_arrived(&plan, 2) == DW_I2C_PLAN_OK);
	assert(!dw_i2c_plan_data_complete(&plan));
	assert(dw_i2c_plan_rx_consumed(&plan, 2) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_data_complete(&plan));
}

static void
test_read_only_has_no_restart_and_stops_last(void)
{
	dw_i2c_plan_t plan;
	uint16_t commands[4];
	size_t count;

	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_10BIT, 0x2ab, NULL, 0, 3,
	    4) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_fill(&plan, 4, 0, commands, 4, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 3);
	expect(commands, count, 0, DW_IC_DATA_CMD_READ);
	expect(commands, count, 1, DW_IC_DATA_CMD_READ);
	expect(commands, count, 2, DW_IC_DATA_CMD_READ | DW_IC_DATA_CMD_STOP);
	assert(dw_i2c_plan_rx_arrived(&plan, 3) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_rx_consumed(&plan, 3) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_data_complete(&plan));
}

static void
test_invalid_requests_leave_plan_unchanged(void)
{
	dw_i2c_plan_t plan, before;
	uint8_t data = 1;

	memset(&plan, 0x5a, sizeof (plan));
	before = plan;
	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x80,
	    &data, 1, 0, 4) == DW_I2C_PLAN_EINVAL);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_10BIT, 0x400,
	    &data, 1, 0, 4) == DW_I2C_PLAN_EINVAL);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_init(&plan, (dw_i2c_address_type_t)9, 0,
	    &data, 1, 0, 4) == DW_I2C_PLAN_EINVAL);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c,
	    NULL, 1, 0, 4) == DW_I2C_PLAN_EINVAL);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c,
	    &data, 0, 0, 4) == DW_I2C_PLAN_EINVAL);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c,
	    &data, 1, 0, 0) == DW_I2C_PLAN_EINVAL);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c,
	    &data, DW_I2C_REQ_MAX + 1U, 0, 4) == DW_I2C_PLAN_EINVAL);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
}

static void
test_bad_fifo_observation_and_rx_accounting_fail_closed(void)
{
	dw_i2c_plan_t plan, before;
	uint16_t commands[4];
	size_t count;
	uint8_t data = 0x55;

	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c,
	    &data, 0, 2, 2) == DW_I2C_PLAN_OK);
	before = plan;
	assert(dw_i2c_plan_fill(&plan, 2, 3, commands, 4, &count) ==
	    DW_I2C_PLAN_EPROTO);
	assert(count == 0);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_rx_arrived(&plan, 1) == DW_I2C_PLAN_EPROTO);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
	assert(dw_i2c_plan_rx_consumed(&plan, 1) == DW_I2C_PLAN_EPROTO);
	assert(memcmp(&plan, &before, sizeof (plan)) == 0);
}

static void
test_partial_output_capacity_is_respected(void)
{
	dw_i2c_plan_t plan;
	const uint8_t data[] = { 0x31, 0x32, 0x33 };
	uint16_t commands[1];
	size_t count;

	assert(dw_i2c_plan_init(&plan, DW_I2C_ADDR_7BIT, 0x2c,
	    data, 3, 0, 4) == DW_I2C_PLAN_OK);
	assert(dw_i2c_plan_fill(&plan, 4, 0, NULL, 0, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 0 && plan.write_issued == 0);
	assert(dw_i2c_plan_fill(&plan, 4, 0, commands, 1, &count) ==
	    DW_I2C_PLAN_OK);
	assert(count == 1);
	expect(commands, count, 0, 0x31);
	assert(plan.write_issued == 1);
}


static void
test_tx_abort_sources_map_to_precise_controller_errors(void)
{
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_7B_ADDR_NOACK) ==
	    DW_I2C_ABORT_ADDR_NACK);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_10ADDR1_NOACK) ==
	    DW_I2C_ABORT_ADDR_NACK);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_10ADDR2_NOACK) ==
	    DW_I2C_ABORT_ADDR_NACK);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_GCALL_NOACK) ==
	    DW_I2C_ABORT_ADDR_NACK);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_TXDATA_NOACK) ==
	    DW_I2C_ABORT_DATA_NACK);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_GCALL_READ) ==
	    DW_I2C_ABORT_BAD_ACK);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_SBYTE_ACKDET) ==
	    DW_I2C_ABORT_BAD_ACK);
	assert(dw_i2c_abort_decode(DW_IC_TX_ARB_LOST) ==
	    DW_I2C_ABORT_ARB_LOST);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_MASTER_DIS) ==
	    DW_I2C_ABORT_DRIVER);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_SBYTE_NORSTRT) ==
	    DW_I2C_ABORT_DRIVER);
	assert(dw_i2c_abort_decode(DW_IC_TX_ABRT_10B_RD_NORSTRT) ==
	    DW_I2C_ABORT_DRIVER);
	assert(dw_i2c_abort_decode(0) == DW_I2C_ABORT_INTERNAL);
	assert(dw_i2c_abort_decode(UINT32_C(1) << 20) ==
	    DW_I2C_ABORT_INTERNAL);
	assert(dw_i2c_abort_decode(DW_IC_TX_ARB_LOST |
	    DW_IC_TX_ABRT_7B_ADDR_NOACK) == DW_I2C_ABORT_ARB_LOST);
}

int
main(void)
{
	test_write_only_fifo_batches_and_stop();
	test_combined_write_read_restarts_and_throttles_rx_fifo();
	test_read_only_has_no_restart_and_stops_last();
	test_invalid_requests_leave_plan_unchanged();
	test_bad_fifo_observation_and_rx_accounting_fail_closed();
	test_partial_output_capacity_is_respected();
	test_tx_abort_sources_map_to_precise_controller_errors();
	(void) puts("DW_I2C_PLAN_TESTS=PASS");
	return (0);
}
