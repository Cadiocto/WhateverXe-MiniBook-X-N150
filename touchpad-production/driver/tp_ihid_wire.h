/*
 * CHUWI MiniBook X N150 — I2C-HID transport wire helper.
 *
 * This is a host-testable transport core informed by FreeBSD iichid and
 * OpenBSD ihidev. It performs no MMIO, timing, IRQ, GPIO, or physical I2C
 * operation by itself. The target illumos adapter must serialize transfers
 * through the I2C nexus and map these message flags to the exact target I2C
 * controller API.
 */
#ifndef TP_IHID_WIRE_H
#define TP_IHID_WIRE_H

#ifdef _KERNEL
#include <sys/types.h>
#include <sys/stdint.h>
#else
#include <stddef.h>
#include <stdint.h>
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define TP_IHID_HID_DESC_SIZE          30U
#define TP_IHID_REPORT_DESC_MAX        4096U
#define TP_IHID_REPORT_DATA_MAX        4096U
#define TP_IHID_REPORT_ID_EXTENDED     15U

/* ACPI I2C SerialBus SlaveAddress is a 7-bit address. Do not shift here. */
#define TP_IHID_ADDR7_MAX              0x7fU

enum tp_ihid_message_flag {
    TP_IHID_MSG_READ       = 0x01U,
    TP_IHID_MSG_NOSTOP     = 0x02U,
    TP_IHID_MSG_NOSTART    = 0x04U
};

typedef struct tp_ihid_message {
    uint8_t flags;
    void *data;
    size_t length;
} tp_ihid_message_t;

typedef int (*tp_ihid_transfer_fn)(void *context, uint16_t address7,
    const tp_ihid_message_t *messages, size_t message_count);

typedef struct tp_ihid_bus_ops {
    void *context;
    tp_ihid_transfer_fn transfer;
} tp_ihid_bus_ops_t;

typedef enum tp_ihid_report_type {
    TP_IHID_REPORT_INPUT = 1,
    TP_IHID_REPORT_OUTPUT = 2,
    TP_IHID_REPORT_FEATURE = 3
} tp_ihid_report_type_t;

typedef enum tp_ihid_status {
    TP_IHID_OK = 0,
    TP_IHID_EINVAL,
    TP_IHID_EBUS,
    TP_IHID_EBAD_DESCRIPTOR,
    TP_IHID_EBUFFER,
    TP_IHID_EPROTO,
    TP_IHID_ENOTSUP
} tp_ihid_status_t;

typedef struct tp_ihid_descriptor {
    uint16_t hid_desc_length;
    uint16_t bcd_version;
    uint16_t report_desc_length;
    uint16_t report_desc_register;
    uint16_t input_register;
    uint16_t max_input_length;
    uint16_t output_register;
    uint16_t max_output_length;
    uint16_t command_register;
    uint16_t data_register;
    uint16_t vendor_id;
    uint16_t product_id;
    uint16_t version_id;
    uint32_t reserved;
} tp_ihid_descriptor_t;

typedef struct tp_ihid_input_frame {
    const uint8_t *payload;
    size_t payload_length;
    uint8_t reset_ack;
} tp_ihid_input_frame_t;

/* Decode the fixed 30-byte HID descriptor; all fields become host-endian. */
tp_ihid_status_t tp_ihid_descriptor_decode(const uint8_t *raw,
    size_t raw_length, tp_ihid_descriptor_t *descriptor);

/* Fetch the 30-byte descriptor from the controller-provided config register. */
tp_ihid_status_t tp_ihid_fetch_descriptor(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, uint16_t config_register,
    tp_ihid_descriptor_t *descriptor, int *bus_status);

/* Fetch exactly wReportDescLength bytes using the register from the descriptor. */
tp_ihid_status_t tp_ihid_fetch_report_descriptor(
    const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, uint8_t *buffer,
    size_t buffer_capacity, size_t *actual_length, int *bus_status);

/* I2C-HID SET_POWER and RESET commands. */
tp_ihid_status_t tp_ihid_set_power(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, const tp_ihid_descriptor_t *descriptor,
    int power_on, int *bus_status);
tp_ihid_status_t tp_ihid_reset(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, const tp_ihid_descriptor_t *descriptor,
    int *bus_status);

/*
 * Read one complete input frame. max_input_length is the descriptor's wire
 * limit; the first two bytes contain the little-endian wire length. A zero
 * length is the special RESET acknowledgement and is not an input report.
 */
tp_ihid_status_t tp_ihid_read_reset_ack(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, const tp_ihid_descriptor_t *descriptor,
    uint8_t *acknowledged, int *bus_status);

tp_ihid_status_t tp_ihid_read_input(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, const tp_ihid_descriptor_t *descriptor,
    uint8_t *wire_buffer, size_t wire_capacity,
    tp_ihid_input_frame_t *frame, int *bus_status);

/*
 * GET_REPORT and SET_REPORT support report IDs >= 15 (extended form).
 * GET_REPORT buffer capacity includes the two-byte response-length prefix;
 * the helper strips that prefix in place after validating the received size.
 */
tp_ihid_status_t tp_ihid_get_report(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, const tp_ihid_descriptor_t *descriptor,
    tp_ihid_report_type_t report_type, uint8_t report_id,
    uint8_t *buffer, size_t buffer_capacity, size_t *actual_length,
    int *bus_status);

tp_ihid_status_t tp_ihid_set_report(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, const tp_ihid_descriptor_t *descriptor,
    tp_ihid_report_type_t report_type, uint8_t report_id,
    const uint8_t *buffer, size_t buffer_length, int *bus_status);

const char *tp_ihid_status_string(tp_ihid_status_t status);

#ifdef __cplusplus
}
#endif
#endif /* TP_IHID_WIRE_H */
