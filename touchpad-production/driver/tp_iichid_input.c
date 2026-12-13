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
#include "tp_iichid_input.h"

#ifdef _KERNEL
#include <sys/errno.h>
#include <sys/systm.h>
#else
#include <errno.h>
#include <string.h>
#endif

/*
 * This is the live-report boundary: the caller passes bytes returned by
 * tp_ihid_read_input(); no fixture or synthetic device response is created
 * here. The HMT decoder validates Report ID, exact payload size and fields.
 */
tp_iichid_input_status_t
 tp_iichid_input_init(tp_iichid_input_core_t *core,
    const tp_hmt_device_t *hmt)
{
    if (core == NULL || hmt == NULL || hmt->report_id == 0 ||
        hmt->contact_slots == 0 || hmt->contact_slots > TP_HMT_MAX_CONTACTS ||
        hmt->payload_bytes == 0)
        return (TP_IICHID_INPUT_EINVAL);

    (void) memset(core, 0, sizeof (*core));
    core->ic_hmt = *hmt;
    tp_pointer_init(&core->ic_pointer);
    core->ic_ready = 1;
    return (TP_IICHID_INPUT_OK);
}

tp_iichid_input_status_t
 tp_iichid_input_report(tp_iichid_input_core_t *core, const uint8_t *report,
    size_t report_length, tp_pointer_event_t *events, size_t event_capacity,
    size_t *event_count)
{
    tp_hmt_frame_t frame;
    tp_pointer_sample_t sample;
    const tp_hmt_contact_t *primary;
    tp_hmt_status_t hmt_status;
    int pointer_status;

    if (event_count == NULL)
        return (TP_IICHID_INPUT_EINVAL);
    *event_count = 0;
    if (core == NULL || core->ic_ready == 0 || report == NULL ||
        (event_capacity != 0 && events == NULL))
        return (TP_IICHID_INPUT_EINVAL);

    hmt_status = tp_hmt_decode(&core->ic_hmt, report, report_length, &frame);
    if (hmt_status != TP_HMT_OK)
        return (TP_IICHID_INPUT_EBAD_REPORT);

    (void) memset(&sample, 0, sizeof (sample));
    primary = tp_hmt_primary_contact(&frame);
    if (primary != NULL) {
        sample.contact_present = 1;
        sample.contact_id = primary->contact_id;
        sample.x = primary->x;
        sample.y = primary->y;
    }
    sample.buttons = frame.buttons;

    pointer_status = tp_pointer_feed(&core->ic_pointer, &sample, events,
        event_capacity, event_count);
    if (pointer_status != 0)
        return (pointer_status == ENOSPC || pointer_status == EOVERFLOW ?
            TP_IICHID_INPUT_EPOINTER : TP_IICHID_INPUT_EINVAL);
    return (TP_IICHID_INPUT_OK);
}

tp_iichid_input_status_t
 tp_iichid_input_reset(tp_iichid_input_core_t *core, tp_pointer_event_t *events,
    size_t event_capacity, size_t *event_count)
{
    if (core == NULL || core->ic_ready == 0)
        return (TP_IICHID_INPUT_EINVAL);
    if (tp_pointer_reset(&core->ic_pointer, events, event_capacity,
        event_count) != 0)
        return (TP_IICHID_INPUT_EPOINTER);
    return (TP_IICHID_INPUT_OK);
}
