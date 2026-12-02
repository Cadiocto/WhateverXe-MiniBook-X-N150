/*
 * CDDL HEADER START
 *
 * The contents of this file are subject to the terms of the
 * Common Development and Distribution License (the "License").
 * You may not use this file except in compliance with the License.
 *
 * A copy of the License is available at http://www.illumos.org/license/CDDL.
 *
 * CDDL HEADER END
 */
#include "dw_i2c_plan.h"

#include <string.h>

int
dw_i2c_plan_init(dw_i2c_plan_t *plan, dw_i2c_address_type_t address_type,
    uint16_t address, const uint8_t *write_data, uint16_t write_length,
    uint16_t read_length, uint16_t rx_fifo_depth)
{
	if (plan == NULL || (write_length == 0 && read_length == 0) ||
	    write_length > DW_I2C_REQ_MAX || read_length > DW_I2C_REQ_MAX ||
	    (write_length != 0 && write_data == NULL) || rx_fifo_depth == 0)
		return (DW_I2C_PLAN_EINVAL);

	switch (address_type) {
	case DW_I2C_ADDR_7BIT:
		if (address > 0x7f)
			return (DW_I2C_PLAN_EINVAL);
		break;
	case DW_I2C_ADDR_10BIT:
		if (address > 0x3ff)
			return (DW_I2C_PLAN_EINVAL);
		break;
	default:
		return (DW_I2C_PLAN_EINVAL);
	}

	(void) memset(plan, 0, sizeof (*plan));
	plan->address = address;
	plan->address_type = address_type;
	plan->write_data = write_data;
	plan->write_length = write_length;
	plan->read_length = read_length;
	plan->rx_fifo_depth = rx_fifo_depth;
	return (DW_I2C_PLAN_OK);
}

int
dw_i2c_plan_fill(dw_i2c_plan_t *plan, uint16_t tx_free,
    uint16_t rx_fifo_level, uint16_t *out, size_t out_capacity,
    size_t *out_count)
{
	dw_i2c_plan_t next;
	size_t limit, n = 0;

	if (out_count == NULL)
		return (DW_I2C_PLAN_EINVAL);
	*out_count = 0;
	if (plan == NULL || (out_capacity != 0 && out == NULL))
		return (DW_I2C_PLAN_EINVAL);

	/* Validate the externally observed FIFO state before changing the plan. */
	if (rx_fifo_level > plan->rx_fifo_depth ||
	    plan->read_pending > plan->read_length ||
	    plan->read_received > plan->read_issued ||
	    plan->read_consumed > plan->read_received ||
	    (uint32_t)plan->read_pending + plan->read_received !=
	    plan->read_issued ||
	    (uint32_t)rx_fifo_level + plan->read_pending >
	    plan->rx_fifo_depth || plan->write_issued > plan->write_length ||
	    plan->read_issued > plan->read_length)
		return (DW_I2C_PLAN_EPROTO);

	next = *plan;
	limit = tx_free;
	if (limit > out_capacity)
		limit = out_capacity;

	while (n < limit && next.write_issued < next.write_length) {
		uint16_t command = next.write_data[next.write_issued];

		if (next.write_issued + 1 == next.write_length &&
		    next.read_length == 0)
			command |= DW_IC_DATA_CMD_STOP;
		out[n++] = command;
		next.write_issued++;
	}

	while (n < limit && next.write_issued == next.write_length &&
	    next.read_issued < next.read_length) {
		uint32_t occupied = (uint32_t)rx_fifo_level +
		    next.read_pending;
		if (occupied >= next.rx_fifo_depth)
			break;

		uint16_t command = DW_IC_DATA_CMD_READ;
		if (next.read_issued == 0 && next.write_length != 0)
			command |= DW_IC_DATA_CMD_RESTART;
		if (next.read_issued + 1 == next.read_length)
			command |= DW_IC_DATA_CMD_STOP;

		out[n++] = command;
		next.read_issued++;
		next.read_pending++;
	}

	*plan = next;
	*out_count = n;
	return (DW_I2C_PLAN_OK);
}

int
dw_i2c_plan_rx_arrived(dw_i2c_plan_t *plan, uint16_t count)
{
	if (plan == NULL || count == 0 || count > plan->read_pending ||
	    (uint32_t)plan->read_received + count > plan->read_issued ||
	    (uint32_t)plan->read_pending + plan->read_received !=
	    plan->read_issued)
		return (DW_I2C_PLAN_EPROTO);

	plan->read_pending -= count;
	plan->read_received += count;
	return (DW_I2C_PLAN_OK);
}

int
dw_i2c_plan_rx_consumed(dw_i2c_plan_t *plan, uint16_t count)
{
	if (plan == NULL || count == 0 ||
	    (uint32_t)plan->read_consumed + count > plan->read_received ||
	    plan->read_consumed > plan->read_received ||
	    (uint32_t)plan->read_pending + plan->read_received !=
	    plan->read_issued)
		return (DW_I2C_PLAN_EPROTO);

	plan->read_consumed += count;
	return (DW_I2C_PLAN_OK);
}

bool
dw_i2c_plan_data_complete(const dw_i2c_plan_t *plan)
{
	return (plan != NULL &&
	    plan->write_issued == plan->write_length &&
	    plan->read_issued == plan->read_length &&
	    plan->read_pending == 0 &&
	    plan->read_received == plan->read_length &&
	    plan->read_consumed == plan->read_length);
}


dw_i2c_abort_kind_t
dw_i2c_abort_decode(uint32_t source)
{
	const uint32_t addr_nack = DW_IC_TX_ABRT_7B_ADDR_NOACK |
	    DW_IC_TX_ABRT_10ADDR1_NOACK | DW_IC_TX_ABRT_10ADDR2_NOACK |
	    DW_IC_TX_ABRT_GCALL_NOACK;
	const uint32_t data_nack = DW_IC_TX_ABRT_TXDATA_NOACK;
	const uint32_t bad_ack = DW_IC_TX_ABRT_GCALL_READ |
	    DW_IC_TX_ABRT_SBYTE_ACKDET;
	const uint32_t driver = DW_IC_TX_ABRT_SBYTE_NORSTRT |
	    DW_IC_TX_ABRT_10B_RD_NORSTRT | DW_IC_TX_ABRT_MASTER_DIS;
	const uint32_t known = addr_nack | data_nack | bad_ack | driver |
	    DW_IC_TX_ARB_LOST;

	if (source == 0)
		return (DW_I2C_ABORT_INTERNAL);

	/* Arbitration loss supersedes incidental NACK bits in the register. */
	if ((source & DW_IC_TX_ARB_LOST) != 0)
		return (DW_I2C_ABORT_ARB_LOST);
	if ((source & addr_nack) != 0)
		return (DW_I2C_ABORT_ADDR_NACK);
	if ((source & data_nack) != 0)
		return (DW_I2C_ABORT_DATA_NACK);
	if ((source & bad_ack) != 0)
		return (DW_I2C_ABORT_BAD_ACK);
	if ((source & driver) != 0)
		return (DW_I2C_ABORT_DRIVER);
	if ((source & ~known) != 0)
		return (DW_I2C_ABORT_INTERNAL);

	return (DW_I2C_ABORT_INTERNAL);
}
