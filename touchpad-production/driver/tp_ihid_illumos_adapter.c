#include "tp_ihid_illumos_adapter.h"

#include <sys/errno.h>
#include <sys/cmn_err.h>
#include <sys/kmem.h>
#include <sys/systm.h>

static int
tp_ihid_i2c_result(const tp_ihid_illumos_bus_t *bus, const char *phase,
    bool ok, uint32_t write_len, uint32_t read_len, const i2c_error_t *error)
{
    if (ok)
        return (0);

    cmn_err(CE_WARN,
        "tp_iichid: I2C_RAW_FAIL phase=%s addr=0x%02x write=%u "
        "read=%u core=%d ctrl=%d",
        phase, bus != NULL ? (uint_t)bus->address7 : 0,
        (uint_t)write_len, (uint_t)read_len,
        error != NULL ? (int)error->i2c_error : -1,
        error != NULL ? (int)error->i2c_ctrl : -1);
    if (error == NULL || error->i2c_error == I2C_CORE_E_OK)
        return (EIO);
    return ((int)error->i2c_error);
}

int
tp_ihid_illumos_bus_init(tp_ihid_illumos_bus_t *bus, i2c_client_t *client,
    uint16_t address7)
{
    const i2c_addr_t *bound;

    if (bus == NULL || client == NULL || address7 > TP_IHID_ADDR7_MAX)
        return (EINVAL);
    bound = i2c_client_addr(client);
    if (bound == NULL || bound->ia_type != I2C_ADDR_7BIT ||
        bound->ia_addr != address7)
        return (EINVAL);
    bus->client = client;
    bus->address7 = address7;
    return (0);
}

void
tp_ihid_illumos_bus_ops_init(tp_ihid_illumos_bus_t *bus,
    tp_ihid_bus_ops_t *ops)
{
    if (ops == NULL)
        return;
    ops->context = bus;
    ops->transfer = tp_ihid_illumos_transfer;
}

int
tp_ihid_illumos_transfer(void *context, uint16_t address7,
    const tp_ihid_message_t *messages, size_t message_count)
{
    tp_ihid_illumos_bus_t *bus = context;
    i2c_error_t error = { I2C_CORE_E_OK, I2C_CTRL_E_OK };
    bool ok;

    if (bus == NULL || bus->client == NULL || messages == NULL ||
        address7 != bus->address7 || address7 > TP_IHID_ADDR7_MAX)
        return (EINVAL);

    if (message_count == 1) {
        const tp_ihid_message_t *m = &messages[0];

        if (m->data == NULL || m->length == 0 ||
            m->length > I2C_RAW_REQ_MAX)
            return (EINVAL);
        if (m->flags == TP_IHID_MSG_READ) {
            ok = i2c_client_transfer(NULL, bus->client, NULL, 0,
                m->data, (uint32_t)m->length, I2C_IO_REQ_F_POLL, &error);
            return (tp_ihid_i2c_result(bus, "single-read", ok, 0,
                (uint32_t)m->length, &error));
        } else if (m->flags == 0) {
            ok = i2c_client_transfer(NULL, bus->client, m->data,
                (uint32_t)m->length, NULL, 0, I2C_IO_REQ_F_POLL, &error);
            return (tp_ihid_i2c_result(bus, "single-write", ok,
                (uint32_t)m->length, 0, &error));
        } else {
            return (EINVAL);
        }
    }
    /*
     * FreeBSD iichid GET_REPORT uses three iic_msg entries: write the
     * command without STOP, read the two-byte response length without
     * STOP, then continue reading the report payload without a new START.
     * These two adjacent read segments are one contiguous I2C read on the
     * wire, so coalesce them into a single native combined write/read.
     */
    if (message_count == 3) {
        const tp_ihid_message_t *command = &messages[0];
        const tp_ihid_message_t *length = &messages[1];
        const tp_ihid_message_t *payload = &messages[2];
        size_t read_total;
        uint8_t *joined;

        if (command->flags != TP_IHID_MSG_NOSTOP ||
            command->data == NULL || command->length == 0 ||
            command->length > I2C_RAW_REQ_MAX ||
            length->flags != (TP_IHID_MSG_READ | TP_IHID_MSG_NOSTOP) ||
            length->data == NULL || length->length != 2 ||
            payload->flags != (TP_IHID_MSG_READ | TP_IHID_MSG_NOSTART) ||
            payload->data == NULL || payload->length == 0 ||
            payload->length > I2C_RAW_REQ_MAX)
            return (EINVAL);

        if (payload->length > I2C_RAW_REQ_MAX - length->length)
            return (EMSGSIZE);
        read_total = length->length + payload->length;
        joined = kmem_alloc(read_total, KM_SLEEP);
        ok = i2c_client_transfer(NULL, bus->client, command->data,
            (uint32_t)command->length, joined, (uint32_t)read_total,
            I2C_IO_REQ_F_POLL, &error);
        if (ok) {
            bcopy(joined, length->data, length->length);
            bcopy(joined + length->length, payload->data, payload->length);
        }
        kmem_free(joined, read_total);
        return (tp_ihid_i2c_result(bus, "get-report-combined", ok,
            (uint32_t)command->length, (uint32_t)read_total, &error));
    }

    if (message_count != 2)
        return (ENOTSUP);

    const tp_ihid_message_t *first = &messages[0];
    const tp_ihid_message_t *second = &messages[1];
    if (first->flags != TP_IHID_MSG_NOSTOP || first->data == NULL ||
        first->length == 0 || first->length > I2C_RAW_REQ_MAX ||
        second->data == NULL || second->length == 0)
        return (EINVAL);

    if (second->flags == TP_IHID_MSG_READ) {
        if (second->length > I2C_RAW_REQ_MAX)
            return (EMSGSIZE);
        ok = i2c_client_transfer(NULL, bus->client, first->data,
            (uint32_t)first->length, second->data, (uint32_t)second->length,
            I2C_IO_REQ_F_POLL, &error);
        return (tp_ihid_i2c_result(bus, "write-restart-read", ok,
            (uint32_t)first->length, (uint32_t)second->length, &error));
    }

    if (second->flags == TP_IHID_MSG_NOSTART) {
        uint32_t total = (uint32_t)first->length +
            (uint32_t)second->length;
        uint8_t *joined;
        if (total > I2C_RAW_REQ_MAX)
            return (EMSGSIZE);
        joined = kmem_alloc(total, KM_SLEEP);
        bcopy(first->data, joined, first->length);
        bcopy(second->data, joined + first->length, second->length);
        ok = i2c_client_transfer(NULL, bus->client, joined,
            (uint32_t)total, NULL, 0, I2C_IO_REQ_F_POLL, &error);
        kmem_free(joined, total);
        return (tp_ihid_i2c_result(bus, "write-joined", ok, total, 0,
            &error));
    }

    return (ENOTSUP);
}
