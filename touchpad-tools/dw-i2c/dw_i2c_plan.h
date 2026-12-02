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
#ifndef DW_I2C_PLAN_H
#define DW_I2C_PLAN_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define DW_I2C_REQ_MAX 256U

/* Synopsys DesignWare DW_IC_DATA_CMD fields. */
#define DW_IC_DATA_CMD_READ       UINT16_C(0x0100)
#define DW_IC_DATA_CMD_STOP       UINT16_C(0x0200)
#define DW_IC_DATA_CMD_RESTART    UINT16_C(0x0400)
#define DW_IC_DATA_CMD_DATA_MASK  UINT16_C(0x00ff)

typedef enum dw_i2c_address_type {
	DW_I2C_ADDR_7BIT = 0,
	DW_I2C_ADDR_10BIT = 1
} dw_i2c_address_type_t;

typedef enum dw_i2c_plan_error {
	DW_I2C_PLAN_OK = 0,
	DW_I2C_PLAN_EINVAL,
	DW_I2C_PLAN_EPROTO
} dw_i2c_plan_error_t;

typedef enum dw_i2c_abort_kind {
	DW_I2C_ABORT_INTERNAL = 0,
	DW_I2C_ABORT_DRIVER,
	DW_I2C_ABORT_ADDR_NACK,
	DW_I2C_ABORT_DATA_NACK,
	DW_I2C_ABORT_BAD_ACK,
	DW_I2C_ABORT_ARB_LOST
} dw_i2c_abort_kind_t;

/* DW_IC_TX_ABRT_SOURCE bit positions from the DesignWare register spec. */
#define DW_IC_TX_ABRT_7B_ADDR_NOACK       (UINT32_C(1) << 0)
#define DW_IC_TX_ABRT_10ADDR1_NOACK       (UINT32_C(1) << 1)
#define DW_IC_TX_ABRT_10ADDR2_NOACK       (UINT32_C(1) << 2)
#define DW_IC_TX_ABRT_TXDATA_NOACK        (UINT32_C(1) << 3)
#define DW_IC_TX_ABRT_GCALL_NOACK         (UINT32_C(1) << 4)
#define DW_IC_TX_ABRT_GCALL_READ          (UINT32_C(1) << 5)
#define DW_IC_TX_ABRT_SBYTE_ACKDET        (UINT32_C(1) << 7)
#define DW_IC_TX_ABRT_SBYTE_NORSTRT       (UINT32_C(1) << 9)
#define DW_IC_TX_ABRT_10B_RD_NORSTRT      (UINT32_C(1) << 10)
#define DW_IC_TX_ABRT_MASTER_DIS          (UINT32_C(1) << 11)
#define DW_IC_TX_ARB_LOST                 (UINT32_C(1) << 12)

typedef struct dw_i2c_plan {
	uint16_t address;
	dw_i2c_address_type_t address_type;
	const uint8_t *write_data;
	uint16_t write_length;
	uint16_t read_length;
	uint16_t write_issued;
	uint16_t read_issued;
	uint16_t read_pending;
	uint16_t read_received;
	uint16_t read_consumed;
	uint16_t rx_fifo_depth;
} dw_i2c_plan_t;

/*
 * Initialize a single-message I2C transaction. The DesignWare planner only
 * builds DATA_CMD words: it never accesses hardware or writes MMIO.
 *
 * A combined write/read request emits all write bytes, a RESTART on the first
 * read request, and STOP on the final command. Read-only requests do not get
 * RESTART. Write-only requests get STOP on their final byte.
 */
int dw_i2c_plan_init(dw_i2c_plan_t *plan, dw_i2c_address_type_t address_type,
    uint16_t address, const uint8_t *write_data, uint16_t write_length,
    uint16_t read_length, uint16_t rx_fifo_depth);

/*
 * Fill at most min(tx_free, out_capacity) TX FIFO commands. rx_fifo_level is
 * the current hardware RXFLR value. Outstanding read commands not yet seen in
 * RXFLR are deducted separately, preventing over-queuing and RX FIFO overflow.
 * A zero-command result is normal back-pressure, not an error.
 */
int dw_i2c_plan_fill(dw_i2c_plan_t *plan, uint16_t tx_free,
    uint16_t rx_fifo_level, uint16_t *out, size_t out_capacity,
    size_t *out_count);

/* Record read requests observed arriving in the hardware RX FIFO. */
int dw_i2c_plan_rx_arrived(dw_i2c_plan_t *plan, uint16_t count);

/* Record bytes drained from the hardware RX FIFO into the request buffer. */
int dw_i2c_plan_rx_consumed(dw_i2c_plan_t *plan, uint16_t count);

/* All commands submitted, all reads received and drained. STOP_DET is separate. */
bool dw_i2c_plan_data_complete(const dw_i2c_plan_t *plan);

/* Convert TX_ABRT_SOURCE into the generic I2C controller error class. */
dw_i2c_abort_kind_t dw_i2c_abort_decode(uint32_t abort_source);

#ifdef __cplusplus
}
#endif

#endif /* DW_I2C_PLAN_H */
