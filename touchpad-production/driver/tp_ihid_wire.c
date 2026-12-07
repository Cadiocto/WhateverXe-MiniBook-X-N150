#include "tp_ihid_wire.h"

#ifdef _KERNEL
#include <sys/systm.h>
#else
#include <string.h>
#endif

#define I2C_HID_CMD_RESET       0x01U
#define I2C_HID_CMD_GET_REPORT  0x02U
#define I2C_HID_CMD_SET_REPORT  0x03U
#define I2C_HID_CMD_SET_POWER   0x08U
#define I2C_HID_POWER_ON        0x00U
#define I2C_HID_POWER_OFF       0x01U

static uint16_t
get_le16(const uint8_t *p)
{
    return ((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t
get_le32(const uint8_t *p)
{
    return ((uint32_t)p[0] | ((uint32_t)p[1] << 8) |
        ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24));
}

static void
put_le16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)(value & 0xffU);
    p[1] = (uint8_t)(value >> 8);
}

static tp_ihid_status_t
validate_bus(const tp_ihid_bus_ops_t *ops, uint16_t address7)
{
    if (ops == NULL || ops->transfer == NULL ||
        address7 > TP_IHID_ADDR7_MAX)
        return (TP_IHID_EINVAL);
    return (TP_IHID_OK);
}

static tp_ihid_status_t
run_transfer(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_message_t *messages, size_t message_count, int *bus_status)
{
    int rc;

    if (bus_status != NULL)
        *bus_status = 0;
    rc = ops->transfer(ops->context, address7, messages, message_count);
    if (rc != 0) {
        if (bus_status != NULL)
            *bus_status = rc;
        return (TP_IHID_EBUS);
    }
    return (TP_IHID_OK);
}

static tp_ihid_status_t
validate_descriptor(const tp_ihid_descriptor_t *d)
{
    if (d == NULL || d->hid_desc_length != TP_IHID_HID_DESC_SIZE ||
        d->bcd_version != 0x0100U || d->report_desc_length == 0 ||
        d->report_desc_length > TP_IHID_REPORT_DESC_MAX ||
        d->max_input_length < 2U ||
        d->max_input_length > TP_IHID_REPORT_DATA_MAX)
        return (TP_IHID_EBAD_DESCRIPTOR);
    return (TP_IHID_OK);
}

tp_ihid_status_t
tp_ihid_descriptor_decode(const uint8_t *raw, size_t raw_length,
    tp_ihid_descriptor_t *d)
{
    if (raw == NULL || d == NULL || raw_length != TP_IHID_HID_DESC_SIZE)
        return (TP_IHID_EINVAL);

    memset(d, 0, sizeof (*d));
    d->hid_desc_length = get_le16(raw + 0);
    d->bcd_version = get_le16(raw + 2);
    d->report_desc_length = get_le16(raw + 4);
    d->report_desc_register = get_le16(raw + 6);
    d->input_register = get_le16(raw + 8);
    d->max_input_length = get_le16(raw + 10);
    d->output_register = get_le16(raw + 12);
    d->max_output_length = get_le16(raw + 14);
    d->command_register = get_le16(raw + 16);
    d->data_register = get_le16(raw + 18);
    d->vendor_id = get_le16(raw + 20);
    d->product_id = get_le16(raw + 22);
    d->version_id = get_le16(raw + 24);
    d->reserved = get_le32(raw + 26);
    return (validate_descriptor(d));
}

tp_ihid_status_t
tp_ihid_fetch_descriptor(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    uint16_t config_register, tp_ihid_descriptor_t *descriptor,
    int *bus_status)
{
    uint8_t reg[2];
    uint8_t raw[TP_IHID_HID_DESC_SIZE];
    tp_ihid_message_t messages[2];
    tp_ihid_status_t status;

    if (descriptor == NULL)
        return (TP_IHID_EINVAL);
    status = validate_bus(ops, address7);
    if (status != TP_IHID_OK)
        return (status);

    put_le16(reg, config_register);
    messages[0].flags = TP_IHID_MSG_NOSTOP;
    messages[0].data = reg;
    messages[0].length = sizeof (reg);
    messages[1].flags = TP_IHID_MSG_READ;
    messages[1].data = raw;
    messages[1].length = sizeof (raw);

    status = run_transfer(ops, address7, messages, 2, bus_status);
    if (status != TP_IHID_OK)
        return (status);
    return (tp_ihid_descriptor_decode(raw, sizeof (raw), descriptor));
}

tp_ihid_status_t
tp_ihid_fetch_report_descriptor(const tp_ihid_bus_ops_t *ops,
    uint16_t address7, const tp_ihid_descriptor_t *descriptor,
    uint8_t *buffer, size_t buffer_capacity, size_t *actual_length,
    int *bus_status)
{
    uint8_t reg[2];
    tp_ihid_message_t messages[2];
    tp_ihid_status_t status;

    if (actual_length != NULL)
        *actual_length = 0;
    status = validate_bus(ops, address7);
    if (status != TP_IHID_OK)
        return (status);
    status = validate_descriptor(descriptor);
    if (status != TP_IHID_OK)
        return (status);
    if (buffer == NULL || buffer_capacity < descriptor->report_desc_length)
        return (TP_IHID_EBUFFER);

    put_le16(reg, descriptor->report_desc_register);
    messages[0].flags = TP_IHID_MSG_NOSTOP;
    messages[0].data = reg;
    messages[0].length = sizeof (reg);
    messages[1].flags = TP_IHID_MSG_READ;
    messages[1].data = buffer;
    messages[1].length = descriptor->report_desc_length;

    status = run_transfer(ops, address7, messages, 2, bus_status);
    if (status == TP_IHID_OK && actual_length != NULL)
        *actual_length = descriptor->report_desc_length;
    return (status);
}

tp_ihid_status_t
tp_ihid_set_power(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, int power_on, int *bus_status)
{
    uint8_t command[4];
    tp_ihid_message_t message;
    tp_ihid_status_t status;

    status = validate_bus(ops, address7);
    if (status != TP_IHID_OK)
        return (status);
    status = validate_descriptor(descriptor);
    if (status != TP_IHID_OK)
        return (status);
    if (power_on != 0 && power_on != 1)
        return (TP_IHID_EINVAL);

    put_le16(command, descriptor->command_register);
    command[2] = power_on ? I2C_HID_POWER_ON : I2C_HID_POWER_OFF;
    command[3] = I2C_HID_CMD_SET_POWER;
    message.flags = 0;
    message.data = command;
    message.length = sizeof (command);
    return (run_transfer(ops, address7, &message, 1, bus_status));
}

tp_ihid_status_t
tp_ihid_reset(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, int *bus_status)
{
    uint8_t command[4];
    tp_ihid_message_t message;
    tp_ihid_status_t status;

    status = validate_bus(ops, address7);
    if (status != TP_IHID_OK)
        return (status);
    status = validate_descriptor(descriptor);
    if (status != TP_IHID_OK)
        return (status);

    put_le16(command, descriptor->command_register);
    command[2] = 0;
    command[3] = I2C_HID_CMD_RESET;
    message.flags = 0;
    message.data = command;
    message.length = sizeof (command);
    return (run_transfer(ops, address7, &message, 1, bus_status));
}

tp_ihid_status_t
tp_ihid_read_reset_ack(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, uint8_t *acknowledged,
    int *bus_status)
{
    uint8_t length_bytes[2] = { 0xffU, 0xffU };
    tp_ihid_message_t message;
    tp_ihid_status_t status;
    uint16_t wire_length;

    if (acknowledged == NULL)
        return (TP_IHID_EINVAL);
    *acknowledged = 0;
    status = validate_bus(ops, address7);
    if (status != TP_IHID_OK)
        return (status);
    status = validate_descriptor(descriptor);
    if (status != TP_IHID_OK)
        return (status);

    /* RESET acknowledgement is a two-byte length-only read. */
    message.flags = TP_IHID_MSG_READ;
    message.data = length_bytes;
    message.length = sizeof (length_bytes);
    status = run_transfer(ops, address7, &message, 1, bus_status);
    if (status != TP_IHID_OK)
        return (status);

    wire_length = get_le16(length_bytes);
    if (wire_length == 0xffffU)
        return (TP_IHID_EPROTO);
    *acknowledged = (wire_length == 0U) ? 1U : 0U;
    return (TP_IHID_OK);
}

tp_ihid_status_t
tp_ihid_read_input(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, uint8_t *wire_buffer,
    size_t wire_capacity, tp_ihid_input_frame_t *frame, int *bus_status)
{
    tp_ihid_message_t message;
    tp_ihid_status_t status;
    uint16_t wire_length;

    if (frame == NULL)
        return (TP_IHID_EINVAL);
    frame->payload = NULL;
    frame->payload_length = 0;
    frame->reset_ack = 0;

    status = validate_bus(ops, address7);
    if (status != TP_IHID_OK)
        return (status);
    status = validate_descriptor(descriptor);
    if (status != TP_IHID_OK)
        return (status);
    if (wire_buffer == NULL ||
        wire_capacity < descriptor->max_input_length)
        return (TP_IHID_EBUFFER);

    message.flags = TP_IHID_MSG_READ;
    message.data = wire_buffer;
    message.length = descriptor->max_input_length;
    status = run_transfer(ops, address7, &message, 1, bus_status);
    if (status != TP_IHID_OK)
        return (status);

    wire_length = get_le16(wire_buffer);
    if (wire_length == 0U) {
        frame->reset_ack = 1;
        return (TP_IHID_OK);
    }
    if (wire_length < 2U || wire_length > descriptor->max_input_length)
        return (TP_IHID_EPROTO);

    frame->payload = wire_buffer + 2;
    frame->payload_length = (size_t)wire_length - 2U;
    return (TP_IHID_OK);
}

static tp_ihid_status_t
validate_report_args(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, tp_ihid_report_type_t type)
{
    tp_ihid_status_t status = validate_bus(ops, address7);
    if (status != TP_IHID_OK)
        return (status);
    status = validate_descriptor(descriptor);
    if (status != TP_IHID_OK)
        return (status);
    if (type != TP_IHID_REPORT_INPUT && type != TP_IHID_REPORT_OUTPUT &&
        type != TP_IHID_REPORT_FEATURE)
        return (TP_IHID_EINVAL);
    return (TP_IHID_OK);
}

tp_ihid_status_t
tp_ihid_get_report(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, tp_ihid_report_type_t report_type,
    uint8_t report_id, uint8_t *buffer, size_t buffer_capacity,
    size_t *actual_length, int *bus_status)
{
    uint8_t command[7];
    uint16_t reported_length;
    size_t command_length;
    tp_ihid_message_t messages[3];
    tp_ihid_status_t status;

    if (actual_length != NULL)
        *actual_length = 0;
    status = validate_report_args(ops, address7, descriptor, report_type);
    if (status != TP_IHID_OK)
        return (status);
    if (buffer == NULL || buffer_capacity < 3U ||
        buffer_capacity > TP_IHID_REPORT_DATA_MAX + 2U)
        return (TP_IHID_EBUFFER);

    put_le16(command, descriptor->command_register);
    command[2] = (uint8_t)((report_id >= TP_IHID_REPORT_ID_EXTENDED ?
        0x0fU : report_id) | ((uint8_t)report_type << 4));
    command[3] = I2C_HID_CMD_GET_REPORT;
    if (report_id >= TP_IHID_REPORT_ID_EXTENDED) {
        command[4] = report_id;
        put_le16(command + 5, descriptor->data_register);
        command_length = 7;
    } else {
        command[4] = (uint8_t)(descriptor->data_register & 0xffU);
        command[5] = (uint8_t)(descriptor->data_register >> 8);
        command[6] = 0;
        command_length = 6;
    }

    messages[0].flags = TP_IHID_MSG_NOSTOP;
    messages[0].data = command;
    messages[0].length = command_length;
    messages[1].flags = TP_IHID_MSG_READ | TP_IHID_MSG_NOSTOP;
    messages[1].data = buffer;
    messages[1].length = 2;
    messages[2].flags = TP_IHID_MSG_READ | TP_IHID_MSG_NOSTART;
    messages[2].data = buffer + 2;
    messages[2].length = buffer_capacity - 2;

    status = run_transfer(ops, address7, messages, 3, bus_status);
    if (status != TP_IHID_OK)
        return (status);

    reported_length = get_le16(buffer);
    if (reported_length == 0xffffU || reported_length < 2U)
        return (TP_IHID_EPROTO);
    if ((size_t)reported_length > buffer_capacity)
        return (TP_IHID_EBUFFER);
    if (report_id != 0 &&
        ((size_t)reported_length <= 2U || buffer[2] != report_id))
        return (TP_IHID_EPROTO);

    /* The I2C-HID response length is followed by the report payload. */
    memmove(buffer, buffer + 2, (size_t)reported_length - 2U);
    if (actual_length != NULL)
        *actual_length = (size_t)reported_length - 2U;
    return (TP_IHID_OK);
}

tp_ihid_status_t
tp_ihid_set_report(const tp_ihid_bus_ops_t *ops, uint16_t address7,
    const tp_ihid_descriptor_t *descriptor, tp_ihid_report_type_t report_type,
    uint8_t report_id, const uint8_t *buffer, size_t buffer_length,
    int *bus_status)
{
    uint8_t command[9];
    size_t command_length;
    uint16_t report_length;
    tp_ihid_message_t messages[2];
    tp_ihid_status_t status;

    status = validate_report_args(ops, address7, descriptor, report_type);
    if (status != TP_IHID_OK)
        return (status);
    if (report_type == TP_IHID_REPORT_INPUT)
        return (TP_IHID_ENOTSUP);
    if (buffer == NULL || buffer_length == 0 ||
        buffer_length > TP_IHID_REPORT_DATA_MAX ||
        buffer_length > (size_t)(UINT16_MAX - 2U))
        return (TP_IHID_EBUFFER);
    report_length = (uint16_t)(buffer_length + 2U);

    put_le16(command, descriptor->command_register);
    command[2] = (uint8_t)((report_id >= TP_IHID_REPORT_ID_EXTENDED ?
        0x0fU : report_id) | ((uint8_t)report_type << 4));
    command[3] = I2C_HID_CMD_SET_REPORT;
    if (report_id >= TP_IHID_REPORT_ID_EXTENDED) {
        command[4] = report_id;
        put_le16(command + 5, descriptor->data_register);
        put_le16(command + 7, report_length);
        command_length = 9;
    } else {
        command[4] = (uint8_t)(descriptor->data_register & 0xffU);
        command[5] = (uint8_t)(descriptor->data_register >> 8);
        put_le16(command + 6, report_length);
        command[8] = 0;
        command_length = 8;
    }

    messages[0].flags = TP_IHID_MSG_NOSTOP;
    messages[0].data = command;
    messages[0].length = command_length;
    messages[1].flags = TP_IHID_MSG_NOSTART;
    messages[1].data = (void *)(uintptr_t)buffer;
    messages[1].length = buffer_length;
    return (run_transfer(ops, address7, messages, 2, bus_status));
}

const char *
tp_ihid_status_string(tp_ihid_status_t status)
{
    switch (status) {
    case TP_IHID_OK: return ("ok");
    case TP_IHID_EINVAL: return ("invalid argument");
    case TP_IHID_EBUS: return ("I2C bus transfer failed");
    case TP_IHID_EBAD_DESCRIPTOR: return ("invalid HID descriptor");
    case TP_IHID_EBUFFER: return ("buffer too small or length out of range");
    case TP_IHID_EPROTO: return ("malformed I2C-HID response");
    case TP_IHID_ENOTSUP: return ("operation not supported");
    default: return ("unknown I2C-HID error");
    }
}
