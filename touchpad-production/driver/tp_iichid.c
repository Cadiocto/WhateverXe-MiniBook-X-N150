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
/*
 * CHUWI MiniBook X N150 — native illumos HID-over-I2C client.
 *
 * The transport uses the genuine i2cnex child and native I2C V1 client API.
 * HID Input Reports are read by a timeout -> taskq work path (I2C may sleep),
 * validated by the descriptor-derived HID/HMT parser, converted into relative
 * pointer and button transitions, then published as Firm_event M_DATA on a
 * STREAMS lower-device endpoint consumed by consms.
 */
#include <sys/types.h>
#include <sys/errno.h>
#include <sys/modctl.h>
#include <sys/conf.h>
#include <sys/devops.h>
#include <sys/debug.h>
#include <sys/ddi.h>
#include <sys/sunddi.h>
#include <sys/stat.h>
#include <sys/cmn_err.h>
#include <sys/kmem.h>
#include <sys/systm.h>
#include <sys/taskq.h>
#include <sys/disp.h>
#include <sys/stream.h>
#include <sys/strsun.h>
#include <sys/stropts.h>
#include <sys/vuid_event.h>
#include <sys/vuid_wheel.h>
#include <sys/msio.h>
#include <sys/i2c/client.h>

#include "tp_ihid_illumos_adapter.h"
#include "tp_hid_layout.h"
#include "tp_hmt_core.h"
#include "tp_iichid_input.h"
#include "tp_pointer_core.h"
#include "tp_vuid_map.h"

#define TP_IICHID_HID_XXXX0000          "XXXX0000"
#define TP_IICHID_HID_PNP0C50           "PNP0C50"
#define TP_IICHID_VENDOR_ID             0x0911U
#define TP_IICHID_PRODUCT_ID            0x5288U
#define TP_IICHID_ATTACH_DELAY_US       1000U
#define TP_IICHID_POLL_INTERVAL_US      10000U
#define TP_IICHID_POLL_ERROR_RESET      3U
#define TP_IICHID_STREAM_BUTTONS        3
#define TP_IICHID_STREAM_WHEELS         0
#define TP_IICHID_SOFT_STATE_BASE       1

#define TP_IICHID_MIN(a, b) ((a) < (b) ? (a) : (b))

typedef struct tp_iichid {
        dev_info_t *ti_dip;
        i2c_client_t *ti_client;
        tp_ihid_illumos_bus_t ti_bus;
        tp_ihid_bus_ops_t ti_bus_ops;
        tp_ihid_descriptor_t ti_desc;
        uint8_t *ti_report_desc;
        size_t ti_report_desc_len;
        uint8_t *ti_input_wire;
        tp_hid_layout_t *ti_layout;
        tp_hmt_device_t ti_hmt;
        tp_iichid_input_core_t ti_input;
        taskq_t *ti_taskq;
        timeout_id_t ti_poll_timeout;
        uint_t ti_poll_interval_us;
        uint_t ti_poll_errors;
        kmutex_t ti_lock;
        kcondvar_t ti_cv;
        queue_t *ti_readq;
        boolean_t ti_sync_init;
        boolean_t ti_powered;
        boolean_t ti_suspended;
        boolean_t ti_stream_open;
        boolean_t ti_poll_enabled;
        boolean_t ti_poll_stopping;
        boolean_t ti_poll_active;
        boolean_t ti_detaching;
        boolean_t ti_recovery_failed;
        int ti_vuid_format;
        uint8_t ti_published_buttons;
        wheel_state ti_wheel_state;
        Ms_parms ti_ms_parms;
        Ms_screen_resolution ti_ms_resolution;
        struct tp_iichid *ti_next;
} tp_iichid_t;

static void *tp_iichid_soft_state;
static kmutex_t tp_iichid_global_lock;
static boolean_t tp_iichid_global_lock_init;
static tp_iichid_t *tp_iichid_instances;

static int tp_iichid_attach(dev_info_t *, ddi_attach_cmd_t);
static int tp_iichid_detach(dev_info_t *, ddi_detach_cmd_t);
static int tp_iichid_getinfo(dev_info_t *, ddi_info_cmd_t, void *, void **);
static int tp_iichid_stream_open(queue_t *, dev_t *, int, int, cred_t *);
static int tp_iichid_stream_close(queue_t *, int, cred_t *);
static int tp_iichid_stream_wput(queue_t *, mblk_t *);
static void tp_iichid_poll_timeout(void *);
static void tp_iichid_poll_task(void *);
static void tp_iichid_poll_error(tp_iichid_t *);
static int tp_iichid_poll_start(tp_iichid_t *);
static void tp_iichid_poll_stop(tp_iichid_t *, boolean_t);
static int tp_iichid_power_reset(tp_iichid_t *);
static void tp_iichid_input_reset_and_publish(tp_iichid_t *);
static boolean_t tp_iichid_emit_event(queue_t *, tp_vuid_event_kind_t,
    int32_t);
static void tp_iichid_publish_events(tp_iichid_t *,
    const tp_pointer_event_t *, size_t);
static tp_iichid_t *tp_iichid_find_queue_locked(queue_t *);
static tp_iichid_t *tp_iichid_find_wqueue_locked(queue_t *);
static void tp_iichid_instance_add_locked(tp_iichid_t *);
static void tp_iichid_instance_remove_locked(tp_iichid_t *);

static struct module_info tp_iichid_module_info = {
        0x5449,
        "tp_iichid",
        0,
        INFPSZ,
        512,
        128
};

static struct qinit tp_iichid_rinit = {
        NULL,
        NULL,
        tp_iichid_stream_open,
        tp_iichid_stream_close,
        NULL,
        &tp_iichid_module_info,
        NULL
};

static struct qinit tp_iichid_winit = {
        tp_iichid_stream_wput,
        NULL,
        NULL,
        NULL,
        NULL,
        &tp_iichid_module_info,
        NULL
};

static struct streamtab tp_iichid_streamtab = {
        &tp_iichid_rinit,
        &tp_iichid_winit,
        NULL,
        NULL
};

static struct cb_ops tp_iichid_cb_ops = {
        nulldev,
        nulldev,
        nodev,
        nodev,
        nodev,
        nodev,
        nodev,
        nodev,
        nodev,
        nodev,
        nodev,
        nochpoll,
        ddi_prop_op,
        &tp_iichid_streamtab,
        D_MP
};

static tp_iichid_t *
 tp_iichid_find_queue_locked(queue_t *rq)
{
        tp_iichid_t *sc;

        ASSERT(MUTEX_HELD(&tp_iichid_global_lock));
        for (sc = tp_iichid_instances; sc != NULL; sc = sc->ti_next) {
                if (sc->ti_readq == rq)
                        return (sc);
        }
        return (NULL);
}

static tp_iichid_t *
 tp_iichid_find_wqueue_locked(queue_t *wq)
{
        tp_iichid_t *sc;

        ASSERT(MUTEX_HELD(&tp_iichid_global_lock));
        for (sc = tp_iichid_instances; sc != NULL; sc = sc->ti_next) {
                if (sc->ti_readq != NULL && WR(sc->ti_readq) == wq)
                        return (sc);
        }
        return (NULL);
}



static void
 tp_iichid_instance_add_locked(tp_iichid_t *sc)
{
        ASSERT(MUTEX_HELD(&tp_iichid_global_lock));
        sc->ti_next = tp_iichid_instances;
        tp_iichid_instances = sc;
}

static void
 tp_iichid_instance_remove_locked(tp_iichid_t *sc)
{
        tp_iichid_t **cursor;

        ASSERT(MUTEX_HELD(&tp_iichid_global_lock));
        for (cursor = &tp_iichid_instances; *cursor != NULL;
            cursor = &(*cursor)->ti_next) {
                if (*cursor == sc) {
                        *cursor = sc->ti_next;
                        sc->ti_next = NULL;
                        return;
                }
        }
}

static int
 tp_iichid_status_to_errno(tp_ihid_status_t status, int bus_status)
{
        if (status == TP_IHID_OK)
                return (0);
        if (status == TP_IHID_EBUFFER)
                return (EMSGSIZE);
        if (status == TP_IHID_EINVAL || status == TP_IHID_EBAD_DESCRIPTOR ||
            status == TP_IHID_EPROTO)
                return (EINVAL);
        (void)bus_status;
        return (EIO);
}

static boolean_t
 tp_iichid_hid_supported(const char *hid)
{
        return (strcmp(hid, TP_IICHID_HID_XXXX0000) == 0 ||
            strcmp(hid, TP_IICHID_HID_PNP0C50) == 0);
}

static int
 tp_iichid_read_firmware_config(dev_info_t *dip, uint16_t *config_reg)
{
        char *hid = NULL;
        int reg;
        int ret = EINVAL;

        reg = ddi_prop_get_int(DDI_DEV_T_ANY, dip, DDI_PROP_DONTPASS,
            "acpi-hid-config-register", -1);
        if (reg < 0 || reg > UINT16_MAX)
                return (EINVAL);
        if (ddi_prop_lookup_string(DDI_DEV_T_ANY, dip, DDI_PROP_DONTPASS,
            "acpi-hid", &hid) != DDI_PROP_SUCCESS)
                return (ENXIO);
        if (hid != NULL && tp_iichid_hid_supported(hid)) {
                *config_reg = (uint16_t)reg;
                ret = 0;
        }
        ddi_prop_free(hid);
        return (ret);
}

static int
 tp_iichid_power_off(tp_iichid_t *sc)
{
        int bus_status = 0;
        tp_ihid_status_t status;

        if (sc->ti_client == NULL || !sc->ti_powered)
                return (0);
        status = tp_ihid_set_power(&sc->ti_bus_ops, sc->ti_bus.address7,
            &sc->ti_desc, 0, &bus_status);
        if (status != TP_IHID_OK)
                return (tp_iichid_status_to_errno(status, bus_status));
        sc->ti_powered = B_FALSE;
        return (0);
}

static int
 tp_iichid_power_reset(tp_iichid_t *sc)
{
        tp_ihid_status_t status;
        uint8_t acknowledged = 0;
        int bus_status = 0;

        status = tp_ihid_set_power(&sc->ti_bus_ops, sc->ti_bus.address7,
            &sc->ti_desc, 1, &bus_status);
        if (status != TP_IHID_OK)
                return (tp_iichid_status_to_errno(status, bus_status));
        sc->ti_powered = B_TRUE;
        delay(drv_usectohz(TP_IICHID_ATTACH_DELAY_US));
        status = tp_ihid_reset(&sc->ti_bus_ops, sc->ti_bus.address7,
            &sc->ti_desc, &bus_status);
        if (status != TP_IHID_OK)
                return (tp_iichid_status_to_errno(status, bus_status));
        delay(drv_usectohz(TP_IICHID_ATTACH_DELAY_US));
        status = tp_ihid_read_reset_ack(&sc->ti_bus_ops,
            sc->ti_bus.address7, &sc->ti_desc, &acknowledged, &bus_status);
        if (status != TP_IHID_OK)
                return (tp_iichid_status_to_errno(status, bus_status));
        if (acknowledged == 0)
                return (ETIMEDOUT);
        return (0);
}

static void
 tp_iichid_schedule_locked(tp_iichid_t *sc)
{
        clock_t ticks;

        ASSERT(MUTEX_HELD(&sc->ti_lock));
        if (!sc->ti_poll_enabled || sc->ti_poll_stopping ||
            !sc->ti_stream_open || sc->ti_poll_timeout != 0 ||
            sc->ti_poll_active || sc->ti_taskq == NULL)
                return;
        ticks = drv_usectohz(sc->ti_poll_interval_us);
        if (ticks <= 0)
                ticks = 1;
        sc->ti_poll_timeout = timeout(tp_iichid_poll_timeout, sc, ticks);
}

static void
 tp_iichid_poll_timeout(void *arg)
{
        tp_iichid_t *sc = arg;
        taskqid_t taskid;

        mutex_enter(&sc->ti_lock);
        sc->ti_poll_timeout = 0;
        if (!sc->ti_poll_enabled || sc->ti_poll_stopping ||
            !sc->ti_stream_open || sc->ti_taskq == NULL) {
                cv_broadcast(&sc->ti_cv);
                mutex_exit(&sc->ti_lock);
                return;
        }
        if (sc->ti_poll_active) {
                tp_iichid_schedule_locked(sc);
                mutex_exit(&sc->ti_lock);
                return;
        }
        sc->ti_poll_active = B_TRUE;
        taskid = taskq_dispatch(sc->ti_taskq, tp_iichid_poll_task, sc,
            TQ_NOSLEEP);
        if (taskid == TASKQID_INVALID) {
                sc->ti_poll_active = B_FALSE;
                tp_iichid_schedule_locked(sc);
                cv_broadcast(&sc->ti_cv);
        }
        mutex_exit(&sc->ti_lock);
}

static boolean_t
 tp_iichid_emit_event(queue_t *rq, tp_vuid_event_kind_t kind, int32_t value)
{
        Firm_event event;
        timestruc_t now;
        mblk_t *mp;

        if (tp_vuid_map_event(kind, value, &event) != 0)
                return (B_FALSE);
        gethrestime(&now);
        event.time.tv_sec = (int32_t)now.tv_sec;
        event.time.tv_usec = (int32_t)(now.tv_nsec / 1000);
        mp = allocb(sizeof (event), BPRI_HI);
        if (mp == NULL)
                return (B_FALSE);
        bcopy(&event, mp->b_wptr, sizeof (event));
        mp->b_wptr += sizeof (event);
        putnext(rq, mp);
        return (B_TRUE);
}

static void
 tp_iichid_publish_events(tp_iichid_t *sc, const tp_pointer_event_t *events,
    size_t event_count)
{
        size_t i;
        queue_t *rq;
        uint8_t desired, published;

        mutex_enter(&sc->ti_lock);
        rq = sc->ti_readq;
        if (rq == NULL || !sc->ti_stream_open || sc->ti_detaching) {
                mutex_exit(&sc->ti_lock);
                return;
        }
        mutex_exit(&sc->ti_lock);

        for (i = 0; events != NULL && i < event_count; i++) {
                tp_vuid_event_kind_t kind;

                switch (events[i].type) {
                case TP_POINTER_EVENT_REL_X:
                        kind = TP_VUID_REL_X;
                        break;
                case TP_POINTER_EVENT_REL_Y:
                        kind = TP_VUID_REL_Y;
                        break;
                default:
                        /* Button state is reconciled below, not edge-only. */
                        continue;
                }
                (void) tp_iichid_emit_event(rq, kind, events[i].value);
        }

        /*
         * Reconcile desired pointer buttons against events actually queued.
         * If allocb() fails for a press/release, the mismatch remains and a
         * later report/error/reset publication retries it. This prevents a
         * single transient allocation failure from permanently losing a
         * button-up edge.
         */
        desired = (sc->ti_input.ic_ready != 0 ?
            (sc->ti_input.ic_pointer.buttons & TP_POINTER_BUTTON_MASK) : 0);
        published = sc->ti_published_buttons;
        if (((desired ^ published) & TP_POINTER_BUTTON_LEFT) != 0) {
                if (tp_iichid_emit_event(rq, TP_VUID_BUTTON_LEFT,
                    (desired & TP_POINTER_BUTTON_LEFT) != 0)) {
                        if (desired & TP_POINTER_BUTTON_LEFT)
                                published |= TP_POINTER_BUTTON_LEFT;
                        else
                                published &= (uint8_t)~TP_POINTER_BUTTON_LEFT;
                }
        }
        if (((desired ^ published) & TP_POINTER_BUTTON_RIGHT) != 0) {
                if (tp_iichid_emit_event(rq, TP_VUID_BUTTON_RIGHT,
                    (desired & TP_POINTER_BUTTON_RIGHT) != 0)) {
                        if (desired & TP_POINTER_BUTTON_RIGHT)
                                published |= TP_POINTER_BUTTON_RIGHT;
                        else
                                published &= (uint8_t)~TP_POINTER_BUTTON_RIGHT;
                }
        }
        sc->ti_published_buttons = published;
}

static void
 tp_iichid_input_reset_and_publish(tp_iichid_t *sc)
{
        tp_pointer_event_t events[TP_POINTER_RESET_MAX_EVENTS];
        size_t count = 0;

        if (sc->ti_input.ic_ready == 0)
                return;
        if (tp_iichid_input_reset(&sc->ti_input, events,
            TP_POINTER_RESET_MAX_EVENTS, &count) == TP_IICHID_INPUT_OK)
                tp_iichid_publish_events(sc, events, count);
}

static void
 tp_iichid_poll_error(tp_iichid_t *sc)
{
        int recover_status;

        if (sc->ti_poll_errors != (uint_t)-1)
                sc->ti_poll_errors++;
        tp_iichid_input_reset_and_publish(sc);
        if (sc->ti_poll_errors < TP_IICHID_POLL_ERROR_RESET)
                return;

        /*
         * Recovery runs in the taskq worker, never in timeout context.
         * The pointer/button state is released before RESET so a lost
         * report cannot leave a button logically held across recovery.
         */
        recover_status = tp_iichid_power_reset(sc);
        if (recover_status == 0) {
                sc->ti_poll_errors = 0;
                mutex_enter(&sc->ti_lock);
                sc->ti_recovery_failed = B_FALSE;
                mutex_exit(&sc->ti_lock);
        } else {
                /* Do not issue RESET on every subsequent 10 ms poll. */
                mutex_enter(&sc->ti_lock);
                sc->ti_recovery_failed = B_TRUE;
                sc->ti_poll_enabled = B_FALSE;
                cv_broadcast(&sc->ti_cv);
                mutex_exit(&sc->ti_lock);
                dev_err(sc->ti_dip, CE_WARN,
                    "HID recovery RESET failed (%d); polling stopped",
                    recover_status);
        }
}

static void
 tp_iichid_poll_task(void *arg)
{
        tp_iichid_t *sc = arg;
        tp_ihid_input_frame_t frame;
        tp_ihid_status_t status;
        tp_pointer_event_t events[TP_POINTER_MAX_EVENTS];
        size_t event_count = 0;
        int bus_status = 0;

        mutex_enter(&sc->ti_lock);
        if (!sc->ti_poll_enabled || sc->ti_poll_stopping ||
            !sc->ti_stream_open || sc->ti_suspended) {
                sc->ti_poll_active = B_FALSE;
                cv_broadcast(&sc->ti_cv);
                mutex_exit(&sc->ti_lock);
                return;
        }
        mutex_exit(&sc->ti_lock);

        status = tp_ihid_read_input(&sc->ti_bus_ops, sc->ti_bus.address7,
            &sc->ti_desc, sc->ti_input_wire, sc->ti_desc.max_input_length,
            &frame, &bus_status);
        if (status != TP_IHID_OK) {
                tp_iichid_poll_error(sc);
        } else if (frame.reset_ack != 0) {
                sc->ti_poll_errors = 0;
                tp_iichid_input_reset_and_publish(sc);
        } else if (frame.payload == NULL || frame.payload_length == 0) {
                tp_iichid_poll_error(sc);
        } else {
                tp_iichid_input_status_t input_status;

                input_status = tp_iichid_input_report(&sc->ti_input,
                    frame.payload, frame.payload_length, events,
                    TP_POINTER_MAX_EVENTS, &event_count);
                if (input_status != TP_IICHID_INPUT_OK) {
                        tp_iichid_poll_error(sc);
                } else {
                        sc->ti_poll_errors = 0;
                        tp_iichid_publish_events(sc, events, event_count);
                }
        }

        mutex_enter(&sc->ti_lock);
        sc->ti_poll_active = B_FALSE;
        cv_broadcast(&sc->ti_cv);
        tp_iichid_schedule_locked(sc);
        mutex_exit(&sc->ti_lock);
}

static int
 tp_iichid_poll_start(tp_iichid_t *sc)
{
        mutex_enter(&sc->ti_lock);
        if (sc->ti_recovery_failed) {
                mutex_exit(&sc->ti_lock);
                return (EIO);
        }
        if (sc->ti_taskq == NULL || !sc->ti_stream_open ||
            sc->ti_suspended || sc->ti_detaching) {
                mutex_exit(&sc->ti_lock);
                return (EINVAL);
        }
        sc->ti_poll_stopping = B_FALSE;
        sc->ti_poll_enabled = B_TRUE;
        tp_iichid_schedule_locked(sc);
        mutex_exit(&sc->ti_lock);
        return (0);
}

static void
 tp_iichid_poll_stop(tp_iichid_t *sc, boolean_t release_buttons)
{
        timeout_id_t timeout_id;

        if (sc->ti_sync_init == B_FALSE)
                return;
        mutex_enter(&sc->ti_lock);
        sc->ti_poll_enabled = B_FALSE;
        sc->ti_poll_stopping = B_TRUE;
        timeout_id = sc->ti_poll_timeout;
        sc->ti_poll_timeout = 0;
        mutex_exit(&sc->ti_lock);

        if (timeout_id != 0)
                (void) untimeout(timeout_id);
        if (sc->ti_taskq != NULL)
                taskq_wait(sc->ti_taskq);

        mutex_enter(&sc->ti_lock);
        while (sc->ti_poll_active)
                cv_wait(&sc->ti_cv, &sc->ti_lock);
        mutex_exit(&sc->ti_lock);
        if (release_buttons)
                tp_iichid_input_reset_and_publish(sc);
}

static int
 tp_iichid_init_input_path(tp_iichid_t *sc)
{
        tp_hid_layout_error_t parse_status;
        tp_hmt_status_t hmt_status;
        tp_iichid_input_status_t input_status;
        size_t wire_required;

        if (sc->ti_desc.max_input_length < 2U ||
            sc->ti_desc.max_input_length > I2C_RAW_REQ_MAX)
                return (EMSGSIZE);
        sc->ti_layout = kmem_zalloc(sizeof (*sc->ti_layout), KM_SLEEP);
        parse_status = tp_hid_layout_parse(sc->ti_report_desc,
            sc->ti_report_desc_len, sc->ti_layout);
        if (parse_status != TP_HID_LAYOUT_OK) {
                dev_err(sc->ti_dip, CE_WARN,
                    "HID Report Descriptor rejected: %s",
                    tp_hid_layout_error_string(parse_status));
                return (EINVAL);
        }
        hmt_status = tp_hmt_configure_layout(sc->ti_layout, &sc->ti_hmt);
        if (hmt_status != TP_HMT_OK) {
                dev_err(sc->ti_dip, CE_WARN,
                    "HID multitouch layout rejected: %s",
                    tp_hmt_status_string(hmt_status));
                return (EINVAL);
        }
        input_status = tp_iichid_input_init(&sc->ti_input, &sc->ti_hmt);
        if (input_status != TP_IICHID_INPUT_OK)
                return (EINVAL);

        wire_required = (size_t)sc->ti_hmt.payload_bytes + 3U;
        if (wire_required > sc->ti_desc.max_input_length)
                return (EMSGSIZE);
        sc->ti_input_wire = kmem_zalloc(sc->ti_desc.max_input_length,
            KM_SLEEP);
        sc->ti_poll_interval_us = ddi_prop_get_int(DDI_DEV_T_ANY, sc->ti_dip,
            DDI_PROP_DONTPASS, "poll-interval-us",
            TP_IICHID_POLL_INTERVAL_US);
        if (sc->ti_poll_interval_us < 1000U ||
            sc->ti_poll_interval_us > 100000U)
                sc->ti_poll_interval_us = TP_IICHID_POLL_INTERVAL_US;
        sc->ti_taskq = taskq_create("tp_iichid", 1, minclsyspri, 1, 1,
            TASKQ_PREPOPULATE);
        if (sc->ti_taskq == NULL)
                return (ENOMEM);
        return (0);
}

static int
 tp_iichid_prepare(tp_iichid_t *sc, uint16_t config_reg)
{
        const i2c_addr_t *addr;
        tp_ihid_status_t status;
        int bus_status = 0;
        int ret;
        size_t report_desc_actual = 0;
        i2c_errno_t i2c_error;

        i2c_error = i2c_client_init(sc->ti_dip, 0, &sc->ti_client);
        if (i2c_error != I2C_CORE_E_OK) {
                dev_err(sc->ti_dip, CE_WARN,
                    "failed to create I2C client: 0x%x", i2c_error);
                return (EIO);
        }
        addr = i2c_client_addr(sc->ti_client);
        if (addr == NULL || addr->ia_type != I2C_ADDR_7BIT ||
            addr->ia_addr > TP_IHID_ADDR7_MAX)
                return (EINVAL);
        if (tp_ihid_illumos_bus_init(&sc->ti_bus, sc->ti_client,
            addr->ia_addr) != 0)
                return (EINVAL);
        tp_ihid_illumos_bus_ops_init(&sc->ti_bus, &sc->ti_bus_ops);

        status = tp_ihid_fetch_descriptor(&sc->ti_bus_ops,
            sc->ti_bus.address7, config_reg, &sc->ti_desc, &bus_status);
        if (status != TP_IHID_OK) {
                dev_err(sc->ti_dip, CE_WARN,
                    "HID descriptor fetch failed: %s (I2C %d)",
                    tp_ihid_status_string(status), bus_status);
                return (tp_iichid_status_to_errno(status, bus_status));
        }
        if (sc->ti_desc.vendor_id != TP_IICHID_VENDOR_ID ||
            sc->ti_desc.product_id != TP_IICHID_PRODUCT_ID) {
                dev_err(sc->ti_dip, CE_WARN,
                    "unexpected HID identity %04x:%04x",
                    sc->ti_desc.vendor_id, sc->ti_desc.product_id);
                return (ENODEV);
        }
        ret = tp_iichid_power_reset(sc);
        if (ret != 0)
                return (ret);

        sc->ti_report_desc_len = sc->ti_desc.report_desc_length;
        if (sc->ti_report_desc_len == 0 ||
            sc->ti_report_desc_len > TP_IHID_REPORT_DESC_MAX)
                return (EMSGSIZE);
        sc->ti_report_desc = kmem_alloc(sc->ti_report_desc_len, KM_SLEEP);
        status = tp_ihid_fetch_report_descriptor(&sc->ti_bus_ops,
            sc->ti_bus.address7, &sc->ti_desc, sc->ti_report_desc,
            sc->ti_report_desc_len, &report_desc_actual, &bus_status);
        if (status != TP_IHID_OK ||
            report_desc_actual != sc->ti_report_desc_len) {
                dev_err(sc->ti_dip, CE_WARN,
                    "Report Descriptor fetch failed: %s (I2C %d, bytes %lu/%lu)",
                    tp_ihid_status_string(status), bus_status,
                    (ulong_t)report_desc_actual,
                    (ulong_t)sc->ti_report_desc_len);
                return (status == TP_IHID_OK ? EIO :
                    tp_iichid_status_to_errno(status, bus_status));
        }
        return (tp_iichid_init_input_path(sc));
}

static void
 tp_iichid_cleanup(tp_iichid_t *sc)
{
        if (sc == NULL)
                return;
        tp_iichid_poll_stop(sc, B_FALSE);
        if (sc->ti_taskq != NULL) {
                taskq_destroy(sc->ti_taskq);
                sc->ti_taskq = NULL;
        }
        (void) tp_iichid_power_off(sc);
        if (sc->ti_input_wire != NULL) {
                kmem_free(sc->ti_input_wire, sc->ti_desc.max_input_length);
                sc->ti_input_wire = NULL;
        }
        if (sc->ti_layout != NULL) {
                kmem_free(sc->ti_layout, sizeof (*sc->ti_layout));
                sc->ti_layout = NULL;
        }
        if (sc->ti_report_desc != NULL) {
                kmem_free(sc->ti_report_desc, sc->ti_report_desc_len);
                sc->ti_report_desc = NULL;
                sc->ti_report_desc_len = 0;
        }
        if (sc->ti_client != NULL) {
                i2c_client_destroy(sc->ti_client);
                sc->ti_client = NULL;
        }
        if (sc->ti_dip != NULL) {
                ddi_set_driver_private(sc->ti_dip, NULL);
                sc->ti_dip = NULL;
        }
        if (sc->ti_sync_init) {
                cv_destroy(&sc->ti_cv);
                mutex_destroy(&sc->ti_lock);
                sc->ti_sync_init = B_FALSE;
        }
        kmem_free(sc, sizeof (*sc));
}

static int
 tp_iichid_stream_open(queue_t *rq, dev_t *devp, int flag, int sflag,
    cred_t *cred_p)
{
        int instance;
        tp_iichid_t **slot;
        tp_iichid_t *sc;
        int ret;

        (void)flag;
        (void)sflag;
        (void)cred_p;
        if (devp == NULL)
                return (EINVAL);
        instance = getminor(*devp);

        /*
         * consms deliberately replaces q_ptr on I_PLINK'ed lower queues
         * with its own consms_lq_t.  Keep the driver's STREAMS lifetime
         * binding in ti_readq and the protected instance list instead of
         * relying on q_ptr after open.
         */
        mutex_enter(&tp_iichid_global_lock);
        slot = ddi_get_soft_state(tp_iichid_soft_state, instance);
        sc = (slot == NULL ? NULL : *slot);
        if (sc == NULL) {
                mutex_exit(&tp_iichid_global_lock);
                return (ENXIO);
        }
        mutex_enter(&sc->ti_lock);
        if (sc->ti_stream_open || sc->ti_suspended || sc->ti_detaching) {
                mutex_exit(&sc->ti_lock);
                mutex_exit(&tp_iichid_global_lock);
                return (EBUSY);
        }
        sc->ti_readq = rq;
        sc->ti_published_buttons = 0;
        sc->ti_stream_open = B_TRUE;
        rq->q_ptr = sc;
        WR(rq)->q_ptr = sc;
        mutex_exit(&sc->ti_lock);

        qprocson(rq);
        ret = tp_iichid_poll_start(sc);
        if (ret != 0) {
                mutex_enter(&sc->ti_lock);
                sc->ti_readq = NULL;
                sc->ti_stream_open = B_FALSE;
                rq->q_ptr = NULL;
                WR(rq)->q_ptr = NULL;
                mutex_exit(&sc->ti_lock);
                qprocsoff(rq);
        }
        mutex_exit(&tp_iichid_global_lock);
        return (ret);
}

static int
 tp_iichid_stream_close(queue_t *rq, int flag, cred_t *cred_p)
{
        tp_iichid_t *sc;

        (void)flag;
        (void)cred_p;
        mutex_enter(&tp_iichid_global_lock);
        sc = tp_iichid_find_queue_locked(rq);
        if (sc == NULL) {
                mutex_exit(&tp_iichid_global_lock);
                return (0);
        }

        /* Stop and drain the worker before publishing final button ups. */
        tp_iichid_poll_stop(sc, B_TRUE);
        mutex_enter(&sc->ti_lock);
        sc->ti_readq = NULL;
        sc->ti_published_buttons = 0;
        sc->ti_stream_open = B_FALSE;
        /* q_ptr may now belong to consms; do not overwrite its linkage. */
        mutex_exit(&sc->ti_lock);
        qprocsoff(rq);
        mutex_exit(&tp_iichid_global_lock);
        return (0);
}

static int
 tp_iichid_stream_wput(queue_t *q, mblk_t *mp)
{
        struct iocblk *iocp;
        tp_iichid_t *sc;
        size_t capacity;
        int value;
        int error = 0;

        switch (DB_TYPE(mp)) {
        case M_IOCTL:
                iocp = (struct iocblk *)mp->b_rptr;
                mutex_enter(&tp_iichid_global_lock);
                sc = tp_iichid_find_wqueue_locked(q);
                if (sc == NULL) {
                        mutex_exit(&tp_iichid_global_lock);
                        miocnak(q, mp, 0, ENXIO);
                        break;
                }
                mutex_enter(&sc->ti_lock);
                mutex_exit(&tp_iichid_global_lock);
                if (sc->ti_detaching || !sc->ti_stream_open) {
                        error = ENXIO;
                        goto ioctl_done;
                }

                switch (iocp->ioc_cmd) {
                case MSIOBUTTONS:
                case VUIDGWHEELCOUNT:
                        if (mp->b_cont == NULL) {
                                error = EINVAL;
                                break;
                        }
                        capacity = (size_t)(mp->b_cont->b_datap->db_lim -
                            mp->b_cont->b_rptr);
                        if (capacity < sizeof (int)) {
                                error = EINVAL;
                                break;
                        }
                        value = (iocp->ioc_cmd == MSIOBUTTONS ?
                            TP_IICHID_STREAM_BUTTONS :
                            TP_IICHID_STREAM_WHEELS);
                        bcopy(&value, mp->b_cont->b_rptr, sizeof (value));
                        mp->b_cont->b_wptr = mp->b_cont->b_rptr +
                            sizeof (value);
                        mutex_exit(&sc->ti_lock);
                        miocack(q, mp, sizeof (value), 0);
                        break;

                case VUIDGFORMAT:
                        if (mp->b_cont == NULL ||
                            (size_t)(mp->b_cont->b_datap->db_lim -
                            mp->b_cont->b_rptr) < sizeof (int)) {
                                error = EINVAL;
                                break;
                        }
                        value = sc->ti_vuid_format;
                        bcopy(&value, mp->b_cont->b_rptr, sizeof (value));
                        mp->b_cont->b_wptr = mp->b_cont->b_rptr +
                            sizeof (value);
                        mutex_exit(&sc->ti_lock);
                        miocack(q, mp, sizeof (value), 0);
                        break;

                case VUIDSFORMAT:
                        if (mp->b_cont == NULL ||
                            MBLKL(mp->b_cont) < sizeof (int)) {
                                error = EINVAL;
                                break;
                        }
                        value = *(int *)mp->b_cont->b_rptr;
                        if (value != VUID_FIRM_EVENT) {
                                error = EINVAL;
                                break;
                        }
                        sc->ti_vuid_format = value;
                        mutex_exit(&sc->ti_lock);
                        miocack(q, mp, 0, 0);
                        break;

                case VUIDSWHEELSTATE:
                        if (mp->b_cont == NULL ||
                            MBLKL(mp->b_cont) < sizeof (wheel_state)) {
                                error = EINVAL;
                                break;
                        }
                        {
                                wheel_state ws;
                                bcopy(mp->b_cont->b_rptr, &ws, sizeof (ws));
                                if (ws.vers != VUID_WHEEL_STATE_VERS ||
                                    ws.id < 0 ||
                                    ws.id >= VUID_WHEEL_MAX_COUNT ||
                                    (ws.stateflags &
                                    ~VUID_WHEEL_STATE_ENABLED) != 0) {
                                        error = EINVAL;
                                        break;
                                }
                                sc->ti_wheel_state = ws;
                        }
                        mutex_exit(&sc->ti_lock);
                        miocack(q, mp, 0, 0);
                        break;

                case MSIOGETPARMS:
                        if (mp->b_cont == NULL ||
                            (size_t)(mp->b_cont->b_datap->db_lim -
                            mp->b_cont->b_rptr) < sizeof (Ms_parms)) {
                                error = EINVAL;
                                break;
                        }
                        bcopy(&sc->ti_ms_parms, mp->b_cont->b_rptr,
                            sizeof (Ms_parms));
                        mp->b_cont->b_wptr = mp->b_cont->b_rptr +
                            sizeof (Ms_parms);
                        mutex_exit(&sc->ti_lock);
                        miocack(q, mp, sizeof (Ms_parms), 0);
                        break;

                case MSIOSETPARMS:
                        if (mp->b_cont == NULL ||
                            MBLKL(mp->b_cont) < sizeof (Ms_parms)) {
                                error = EINVAL;
                                break;
                        }
                        bcopy(mp->b_cont->b_rptr, &sc->ti_ms_parms,
                            sizeof (Ms_parms));
                        mutex_exit(&sc->ti_lock);
                        miocack(q, mp, 0, 0);
                        break;

                case MSIOSRESOLUTION:
                        if (mp->b_cont == NULL ||
                            MBLKL(mp->b_cont) <
                            sizeof (Ms_screen_resolution)) {
                                error = EINVAL;
                                break;
                        }
                        {
                                Ms_screen_resolution resolution;
                                bcopy(mp->b_cont->b_rptr, &resolution,
                                    sizeof (resolution));
                                if (resolution.height < 0 ||
                                    resolution.width < 0) {
                                        error = EINVAL;
                                        break;
                                }
                                sc->ti_ms_resolution = resolution;
                        }
                        mutex_exit(&sc->ti_lock);
                        miocack(q, mp, 0, 0);
                        break;

                default:
                        error = ENOTTY;
                        break;
                }
                if (error != 0) {
                        mutex_exit(&sc->ti_lock);
                        miocnak(q, mp, 0, error);
                }
                break;
        case M_FLUSH:
                if (*mp->b_rptr & FLUSHW)
                        flushq(q, FLUSHDATA);
                if (*mp->b_rptr & FLUSHR)
                        qreply(q, mp);
                else
                        freemsg(mp);
                break;
        default:
                freemsg(mp);
                break;
        }
        return (0);

ioctl_done:
        mutex_exit(&sc->ti_lock);
        miocnak(q, mp, 0, error);
        return (0);
}

static int
 tp_iichid_getinfo(dev_info_t *dip, ddi_info_cmd_t command, void *arg,
    void **result)
{
        int instance = getminor((dev_t)(uintptr_t)arg);
        tp_iichid_t **slot;
        tp_iichid_t *sc;

        if (result == NULL)
                return (DDI_FAILURE);
        switch (command) {
        case DDI_INFO_DEVT2DEVINFO:
                mutex_enter(&tp_iichid_global_lock);
                slot = ddi_get_soft_state(tp_iichid_soft_state, instance);
                sc = (slot == NULL ? NULL : *slot);
                if (sc != NULL)
                        *result = sc->ti_dip;
                mutex_exit(&tp_iichid_global_lock);
                return (sc == NULL ? DDI_FAILURE : DDI_SUCCESS);
        case DDI_INFO_DEVT2INSTANCE:
                *result = (void *)(uintptr_t)instance;
                return (DDI_SUCCESS);
        default:
                (void)dip;
                return (DDI_FAILURE);
        }
}

static int
 tp_iichid_attach(dev_info_t *dip, ddi_attach_cmd_t command)
{
        tp_iichid_t **slot;
        tp_iichid_t *sc;
        uint16_t config_reg;
        int instance = ddi_get_instance(dip);
        int ret;

        if (command == DDI_RESUME) {
                mutex_enter(&tp_iichid_global_lock);
                slot = ddi_get_soft_state(tp_iichid_soft_state, instance);
                sc = (slot == NULL ? NULL : *slot);
                if (sc == NULL || !sc->ti_suspended) {
                        mutex_exit(&tp_iichid_global_lock);
                        return (DDI_FAILURE);
                }
                ret = tp_iichid_power_reset(sc);
                if (ret != 0) {
                        mutex_exit(&tp_iichid_global_lock);
                        return (DDI_FAILURE);
                }
                mutex_enter(&sc->ti_lock);
                sc->ti_recovery_failed = B_FALSE;
                sc->ti_poll_errors = 0;
                sc->ti_suspended = B_FALSE;
                mutex_exit(&sc->ti_lock);
                if (sc->ti_stream_open && tp_iichid_poll_start(sc) != 0) {
                        mutex_enter(&sc->ti_lock);
                        sc->ti_suspended = B_TRUE;
                        mutex_exit(&sc->ti_lock);
                        (void)tp_iichid_power_off(sc);
                        mutex_exit(&tp_iichid_global_lock);
                        return (DDI_FAILURE);
                }
                mutex_exit(&tp_iichid_global_lock);
                return (DDI_SUCCESS);
        }
        if (command != DDI_ATTACH)
                return (DDI_FAILURE);

        if ((ret = tp_iichid_read_firmware_config(dip, &config_reg)) != 0) {
                dev_err(dip, CE_WARN,
                    "missing ACPI HID/config-register firmware properties");
                return (DDI_FAILURE);
        }
        if (ddi_soft_state_zalloc(tp_iichid_soft_state, instance) !=
            DDI_SUCCESS)
                return (DDI_FAILURE);
        slot = ddi_get_soft_state(tp_iichid_soft_state, instance);
        sc = kmem_zalloc(sizeof (*sc), KM_SLEEP);
        *slot = sc;
        sc->ti_dip = dip;
        sc->ti_vuid_format = VUID_FIRM_EVENT;
        sc->ti_wheel_state.vers = VUID_WHEEL_STATE_VERS;
        sc->ti_wheel_state.id = 0;
        sc->ti_wheel_state.stateflags = 0;
        mutex_init(&sc->ti_lock, NULL, MUTEX_DRIVER, NULL);
        cv_init(&sc->ti_cv, NULL, CV_DRIVER, NULL);
        sc->ti_sync_init = B_TRUE;

        ret = tp_iichid_prepare(sc, config_reg);
        if (ret != 0) {
                dev_err(dip, CE_WARN, "HID-over-I2C input attach failed: %d",
                    ret);
                *slot = NULL;
                tp_iichid_cleanup(sc);
                ddi_soft_state_free(tp_iichid_soft_state, instance);
                return (DDI_FAILURE);
        }
        ddi_set_driver_private(dip, sc);
        mutex_enter(&tp_iichid_global_lock);
        tp_iichid_instance_add_locked(sc);
        mutex_exit(&tp_iichid_global_lock);
        if (ddi_create_minor_node(dip, "mouse", S_IFCHR,
            (minor_t)instance, DDI_NT_MOUSE, 0) != DDI_SUCCESS) {
                mutex_enter(&tp_iichid_global_lock);
                tp_iichid_instance_remove_locked(sc);
                mutex_exit(&tp_iichid_global_lock);
                *slot = NULL;
                tp_iichid_cleanup(sc);
                ddi_soft_state_free(tp_iichid_soft_state, instance);
                return (DDI_FAILURE);
        }
        ddi_report_dev(dip);
        return (DDI_SUCCESS);
}

static int
 tp_iichid_detach(dev_info_t *dip, ddi_detach_cmd_t command)
{
        int instance = ddi_get_instance(dip);
        tp_iichid_t **slot = ddi_get_soft_state(tp_iichid_soft_state,
            instance);
        tp_iichid_t *sc = (slot == NULL ? NULL : *slot);
        int ret;

        if (sc == NULL)
                return (DDI_FAILURE);
        if (command == DDI_SUSPEND) {
                mutex_enter(&tp_iichid_global_lock);
                mutex_enter(&sc->ti_lock);
                sc->ti_suspended = B_TRUE;
                mutex_exit(&sc->ti_lock);
                tp_iichid_poll_stop(sc, B_TRUE);
                ret = tp_iichid_power_off(sc);
                if (ret != 0) {
                        mutex_enter(&sc->ti_lock);
                        sc->ti_suspended = B_FALSE;
                        mutex_exit(&sc->ti_lock);
                        if (sc->ti_stream_open)
                                (void) tp_iichid_poll_start(sc);
                        mutex_exit(&tp_iichid_global_lock);
                        return (DDI_FAILURE);
                }
                mutex_exit(&tp_iichid_global_lock);
                return (DDI_SUCCESS);
        }
        if (command != DDI_DETACH)
                return (DDI_FAILURE);

        mutex_enter(&tp_iichid_global_lock);
        mutex_enter(&sc->ti_lock);
        if (sc->ti_stream_open || sc->ti_detaching) {
                mutex_exit(&sc->ti_lock);
                mutex_exit(&tp_iichid_global_lock);
                return (DDI_FAILURE);
        }
        sc->ti_detaching = B_TRUE;
        mutex_exit(&sc->ti_lock);
        tp_iichid_instance_remove_locked(sc);
        mutex_exit(&tp_iichid_global_lock);

        tp_iichid_poll_stop(sc, B_FALSE);
        ret = tp_iichid_power_off(sc);
        if (ret != 0) {
                mutex_enter(&tp_iichid_global_lock);
                mutex_enter(&sc->ti_lock);
                sc->ti_detaching = B_FALSE;
                mutex_exit(&sc->ti_lock);
                tp_iichid_instance_add_locked(sc);
                mutex_exit(&tp_iichid_global_lock);
                return (DDI_FAILURE);
        }

        ddi_remove_minor_node(dip, NULL);
        tp_iichid_cleanup(sc);
        *slot = NULL;
        ddi_soft_state_free(tp_iichid_soft_state, instance);
        return (DDI_SUCCESS);
}

static struct dev_ops tp_iichid_dev_ops = {
        .devo_rev = DEVO_REV,
        .devo_refcnt = 0,
        .devo_getinfo = tp_iichid_getinfo,
        .devo_identify = nulldev,
        .devo_probe = nulldev,
        .devo_attach = tp_iichid_attach,
        .devo_detach = tp_iichid_detach,
        .devo_reset = nodev,
        .devo_cb_ops = &tp_iichid_cb_ops,
        .devo_bus_ops = NULL,
        .devo_power = NULL,
        .devo_quiesce = ddi_quiesce_not_needed
};

static struct modldrv tp_iichid_modldrv = {
        .drv_modops = &mod_driverops,
        .drv_linkinfo = "CHUWI HID-over-I2C touchpad input driver",
        .drv_dev_ops = &tp_iichid_dev_ops
};

static struct modlinkage tp_iichid_modlinkage = {
        .ml_rev = MODREV_1,
        .ml_linkage = { &tp_iichid_modldrv, NULL }
};

int
_init(void)
{
        int ret;

        ret = ddi_soft_state_init(&tp_iichid_soft_state,
            sizeof (tp_iichid_t *), TP_IICHID_SOFT_STATE_BASE);
        if (ret != 0)
                return (ret);
        mutex_init(&tp_iichid_global_lock, NULL, MUTEX_DRIVER, NULL);
        tp_iichid_global_lock_init = B_TRUE;
        ret = mod_install(&tp_iichid_modlinkage);
        if (ret != 0) {
                mutex_destroy(&tp_iichid_global_lock);
                tp_iichid_global_lock_init = B_FALSE;
                ddi_soft_state_fini(&tp_iichid_soft_state);
        }
        return (ret);
}

int
_fini(void)
{
        int ret = mod_remove(&tp_iichid_modlinkage);

        if (ret == 0) {
                if (tp_iichid_global_lock_init) {
                        mutex_destroy(&tp_iichid_global_lock);
                        tp_iichid_global_lock_init = B_FALSE;
                }
                ddi_soft_state_fini(&tp_iichid_soft_state);
        }
        return (ret);
}

int
_info(struct modinfo *modinfop)
{
        return (mod_info(&tp_iichid_modlinkage, modinfop));
}
