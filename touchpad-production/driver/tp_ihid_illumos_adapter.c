#include "tp_ihid_illumos_adapter.h"

#include <sys/errno.h>
#include <sys/atomic.h>
#include <sys/cmn_err.h>
#include <sys/kmem.h>
#include <sys/systm.h>

/* One module-wide sequence is shared by the adapter and the LPSS callback. */
static uint64_t tp_ihid_request_sequence;
static uint64_t tp_ihid_success_sequence;

static const char *
tp_ihid_core_error_name(i2c_errno_t error)
{
    switch (error) {
    case I2C_CORE_E_OK: return ("ok");
    case I2C_CORE_E_CONTROLLER: return ("controller-error");
    case I2C_CORE_E_BAD_ADDR_TYPE: return ("bad-address-type");
    case I2C_CORE_E_BAD_ADDR: return ("bad-address");
    case I2C_CORE_E_UNSUP_ADDR_TYPE: return ("unsupported-address-type");
    case I2C_CORE_E_NEED_READ_OR_WRITE: return ("empty-request");
    case I2C_CORE_E_BAD_I2C_REQ_FLAGS: return ("bad-request-flags");
    case I2C_CORE_E_BAD_I2C_REQ_READ_LEN: return ("bad-read-length");
    case I2C_CORE_E_BAD_I2C_REQ_WRITE_LEN: return ("bad-write-length");
    default: return ("other-core-or-api-error");
    }
}

static const char *
tp_ihid_ctrl_error_name(i2c_ctrl_error_t error)
{
    switch (error) {
    case I2C_CTRL_E_OK: return ("ok");
    case I2C_CTRL_E_INTERNAL: return ("internal");
    case I2C_CTRL_E_DRIVER: return ("driver-validation");
    case I2C_CTRL_E_UNSUP_CMD: return ("unsupported-command");
    case I2C_CTRL_E_BUS_BUSY: return ("bus-busy");
    case I2C_CTRL_E_ADDR_NACK: return ("address-nack");
    case I2C_CTRL_E_DATA_NACK: return ("data-nack");
    case I2C_CTRL_E_NACK: return ("nack");
    case I2C_CTRL_E_ARB_LOST: return ("arbitration-lost");
    case I2C_CTRL_E_BAD_ACK: return ("bad-ack");
    case I2C_CTRL_E_REQ_TO: return ("request-timeout");
    case I2C_CTRL_E_BAD_SMBUS_RLEN: return ("bad-smbus-read-length");
    case I2C_CTRL_E_SMBUS_CLOCK_LOW: return ("smbus-clock-low");
    default: return ("unknown-controller-error");
    }
}

static int
tp_ihid_adapter_reject(uint64_t request_id, const char *phase,
    const char *reason, uint16_t address7, uint32_t flags0, uint32_t flags1,
    uint32_t write_len, uint32_t read_len, bool write_buffer,
    bool read_buffer, int error)
{
    cmn_err(CE_WARN,
        "tp_iichid: I2C_API_REJECT req=%llu layer=hid-i2c-adapter "
        "phase=%s stage=request-validation reason=%s addr_type=%u "
        "addr=0x%02x msg_flags=0x%x/0x%x api_flags=0x%x "
        "write=%u read=%u write_buf=%u read_buf=%u errno=%d",
        (u_longlong_t)request_id, phase, reason, I2C_ADDR_7BIT,
        (uint_t)address7, flags0, flags1, I2C_IO_REQ_F_POLL,
        write_len, read_len, write_buffer, read_buffer, error);
    return (error);
}

static int
tp_ihid_i2c_result(uint64_t request_id, const char *phase,
    uint16_t address7, uint32_t flags0, uint32_t flags1,
    uint32_t write_len, uint32_t read_len, bool write_buffer,
    bool read_buffer, bool ok, bool provider_callback,
    const i2c_error_t *error)
{
    bool error_valid;

    if (ok) {
        uint64_t success_number = atomic_inc_64_nv(&tp_ihid_success_sequence);

        /* HID polling can be frequent; sample successes to avoid log floods. */
        if ((success_number & 0xffU) == 1) {
            cmn_err(CE_NOTE,
                "tp_iichid: I2C_RAW_OK req=%llu phase=%s addr=0x%02x "
                "write=%u read=%u provider_callback=%u sample=%llu",
                (u_longlong_t)request_id, phase, (uint_t)address7,
                write_len, read_len, provider_callback,
                (u_longlong_t)success_number);
        }
        return (0);
    }

    error_valid = error != NULL &&
        (error->i2c_error != I2C_CORE_E_OK ||
        error->i2c_ctrl != I2C_CTRL_E_OK);
    cmn_err(CE_WARN,
        "tp_iichid: I2C_RAW_FAIL req=%llu layer=hid-i2c-adapter "
        "phase=%s stage=client-transfer addr_type=%u addr=0x%02x "
        "msg_flags=0x%x/0x%x api_flags=0x%x write=%u read=%u "
        "write_buf=%u read_buf=%u core=%d core_name=%s "
        "ctrl=%d ctrl_name=%s error_valid=%u provider_callback=%u",
        (u_longlong_t)request_id, phase, I2C_ADDR_7BIT,
        (uint_t)address7, flags0, flags1, I2C_IO_REQ_F_POLL,
        write_len, read_len, write_buffer, read_buffer,
        error != NULL ? (int)error->i2c_error : -1,
        error != NULL ? tp_ihid_core_error_name(error->i2c_error) :
        "unavailable",
        error != NULL ? (int)error->i2c_ctrl : -1,
        error != NULL ? tp_ihid_ctrl_error_name(error->i2c_ctrl) :
        "unavailable",
        error_valid, provider_callback);
    /* Do not turn a failed transfer with absent error data into success. */
    if (!error_valid || error->i2c_error == I2C_CORE_E_OK)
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
    uint64_t request_id = atomic_inc_64_nv(&tp_ihid_request_sequence) |
        (UINT64_C(1) << 63);
    bool provider_callback = false;
    bool ok;

    if (bus == NULL || bus->client == NULL || messages == NULL ||
        address7 != bus->address7 || address7 > TP_IHID_ADDR7_MAX)
        return (tp_ihid_adapter_reject(request_id, "adapter-entry",
            "bus-client-message-or-address-invalid", address7, 0, 0,
            0, 0, false, false, EINVAL));

    if (message_count == 1) {
        const tp_ihid_message_t *m = &messages[0];

        if (m->data == NULL || m->length == 0 ||
            m->length > I2C_RAW_REQ_MAX)
            return (tp_ihid_adapter_reject(request_id, "single-message",
                "single-buffer-or-length-invalid", address7, m->flags, 0,
                m->flags == TP_IHID_MSG_READ ? 0 : (uint32_t)m->length,
                m->flags == TP_IHID_MSG_READ ? (uint32_t)m->length : 0,
                m->flags != TP_IHID_MSG_READ && m->data != NULL,
                m->flags == TP_IHID_MSG_READ && m->data != NULL,
                EINVAL));
        if (m->flags == TP_IHID_MSG_READ) {
            ok = i2c_client_transfer_tagged(NULL, bus->client, request_id,
                &provider_callback, NULL, 0, m->data, (uint32_t)m->length,
                I2C_IO_REQ_F_POLL, &error);
            return (tp_ihid_i2c_result(request_id, "single-read", address7,
                m->flags, 0, 0, (uint32_t)m->length, false, true, ok,
                provider_callback, &error));
        } else if (m->flags == 0) {
            ok = i2c_client_transfer_tagged(NULL, bus->client, request_id,
                &provider_callback, m->data, (uint32_t)m->length, NULL, 0,
                I2C_IO_REQ_F_POLL, &error);
            return (tp_ihid_i2c_result(request_id, "single-write", address7,
                m->flags, 0, (uint32_t)m->length, 0, true, false, ok,
                provider_callback, &error));
        }
        return (tp_ihid_adapter_reject(request_id, "single-message",
            "message-flags-unsupported", address7, m->flags, 0,
            0, 0, m->data != NULL, m->data != NULL, EINVAL));
    }

    /*
     * FreeBSD iichid GET_REPORT uses three iic_msg entries: write the
     * command without STOP, read the two-byte response length without STOP,
     * then continue reading the report payload without a new START. These
     * adjacent reads are one contiguous native combined write/read.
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
            return (tp_ihid_adapter_reject(request_id, "get-report",
                "three-message-sequence-invalid", address7,
                command->flags, length->flags,
                (uint32_t)command->length, (uint32_t)length->length +
                (uint32_t)payload->length, command->data != NULL,
                length->data != NULL && payload->data != NULL, EINVAL));

        if (payload->length > I2C_RAW_REQ_MAX - length->length)
            return (tp_ihid_adapter_reject(request_id, "get-report",
                "combined-read-length-exceeds-global-api-limit", address7,
                command->flags, payload->flags,
                (uint32_t)command->length,
                (uint32_t)length->length + (uint32_t)payload->length,
                command->data != NULL, true, EMSGSIZE));
        read_total = length->length + payload->length;
        joined = kmem_alloc(read_total, KM_SLEEP);
        ok = i2c_client_transfer_tagged(NULL, bus->client, request_id,
            &provider_callback, command->data, (uint32_t)command->length,
            joined, (uint32_t)read_total, I2C_IO_REQ_F_POLL, &error);
        if (ok) {
            bcopy(joined, length->data, length->length);
            bcopy(joined + length->length, payload->data, payload->length);
        }
        kmem_free(joined, read_total);
        return (tp_ihid_i2c_result(request_id, "get-report-combined",
            address7, command->flags, payload->flags,
            (uint32_t)command->length, (uint32_t)read_total, true, true,
            ok, provider_callback, &error));
    }

    if (message_count != 2)
        return (tp_ihid_adapter_reject(request_id, "multi-message",
            "message-count-unsupported", address7, 0, 0, 0, 0,
            false, false, ENOTSUP));

    const tp_ihid_message_t *first = &messages[0];
    const tp_ihid_message_t *second = &messages[1];
    if (first->flags != TP_IHID_MSG_NOSTOP || first->data == NULL ||
        first->length == 0 || first->length > I2C_RAW_REQ_MAX ||
        second->data == NULL || second->length == 0)
        return (tp_ihid_adapter_reject(request_id, "two-message",
            "write-first-or-second-buffer-invalid", address7,
            first->flags, second->flags, (uint32_t)first->length,
            (uint32_t)second->length, first->data != NULL,
            second->data != NULL, EINVAL));

    if (second->flags == TP_IHID_MSG_READ) {
        if (second->length > I2C_RAW_REQ_MAX)
            return (tp_ihid_adapter_reject(request_id, "write-restart-read",
                "read-length-exceeds-global-api-limit", address7,
                first->flags, second->flags, (uint32_t)first->length,
                (uint32_t)second->length, true, true, EMSGSIZE));
        ok = i2c_client_transfer_tagged(NULL, bus->client, request_id,
            &provider_callback, first->data, (uint32_t)first->length,
            second->data, (uint32_t)second->length, I2C_IO_REQ_F_POLL,
            &error);
        return (tp_ihid_i2c_result(request_id, "write-restart-read",
            address7, first->flags, second->flags,
            (uint32_t)first->length, (uint32_t)second->length,
            true, true, ok, provider_callback, &error));
    }

    if (second->flags == TP_IHID_MSG_NOSTART) {
        uint32_t total = (uint32_t)first->length +
            (uint32_t)second->length;
        uint8_t *joined;
        if (total > I2C_RAW_REQ_MAX)
            return (tp_ihid_adapter_reject(request_id, "write-joined",
                "combined-write-length-exceeds-global-api-limit", address7,
                first->flags, second->flags, total, 0, true, false,
                EMSGSIZE));
        joined = kmem_alloc(total, KM_SLEEP);
        bcopy(first->data, joined, first->length);
        bcopy(second->data, joined + first->length, second->length);
        ok = i2c_client_transfer_tagged(NULL, bus->client, request_id,
            &provider_callback, joined, total, NULL, 0, I2C_IO_REQ_F_POLL,
            &error);
        kmem_free(joined, total);
        return (tp_ihid_i2c_result(request_id, "write-joined", address7,
            first->flags, second->flags, total, 0, true, false, ok,
            provider_callback, &error));
    }

    return (tp_ihid_adapter_reject(request_id, "two-message",
        "second-message-flags-unsupported", address7,
        first->flags, second->flags, (uint32_t)first->length,
        (uint32_t)second->length, true, true, ENOTSUP));
}
