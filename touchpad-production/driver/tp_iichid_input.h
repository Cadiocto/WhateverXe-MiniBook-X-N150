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
#ifndef TP_IICHID_INPUT_H
#define TP_IICHID_INPUT_H

#include "tp_hmt_core.h"
#include "tp_pointer_core.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct tp_iichid_input_core {
    tp_hmt_device_t ic_hmt;
    tp_pointer_state_t ic_pointer;
    uint8_t ic_ready;
} tp_iichid_input_core_t;

typedef enum tp_iichid_input_status {
    TP_IICHID_INPUT_OK = 0,
    TP_IICHID_INPUT_EINVAL,
    TP_IICHID_INPUT_EBAD_REPORT,
    TP_IICHID_INPUT_EPOINTER
} tp_iichid_input_status_t;

/* Initialize from the already parsed, descriptor-derived HMT layout. */
tp_iichid_input_status_t tp_iichid_input_init(tp_iichid_input_core_t *,
    const tp_hmt_device_t *);

/* Decode one complete HID Input Report, including its Report ID byte. */
tp_iichid_input_status_t tp_iichid_input_report(tp_iichid_input_core_t *,
    const uint8_t *, size_t, tp_pointer_event_t *, size_t, size_t *);

/* Reset contact baseline and synthesize releases for any held buttons. */
tp_iichid_input_status_t tp_iichid_input_reset(tp_iichid_input_core_t *,
    tp_pointer_event_t *, size_t, size_t *);

#ifdef __cplusplus
}
#endif
#endif /* TP_IICHID_INPUT_H */
