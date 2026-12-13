/*
 * CHUWI MiniBook X N150 — HID multitouch report decoder.
 *
 * This bounded report decoder consumes the project's parsed HID Report
 * Descriptor layout and runs in both host regression builds and the native
 * tp_iichid kernel module. It handles the device's Precision Touchpad-style
 * Finger collections, Contact Count, Contact ID, Confidence/Tip Switch,
 * absolute X/Y and report-level button fields.
 *
 * This is a project-owned implementation, not a source port of FreeBSD
 * hmt(4) or a BSD-derived HID Core. Keep that distinction explicit in reports.
 */
#ifndef TP_HMT_CORE_H
#define TP_HMT_CORE_H

#ifdef _KERNEL
#include <sys/types.h>
#include <sys/stdint.h>
#else
#include <stddef.h>
#include <stdint.h>
#endif

#include "tp_hid_layout.h"

#ifdef __cplusplus
extern "C" {
#endif

#define TP_HMT_MAX_CONTACTS 5U
#define TP_HMT_BUTTON_LEFT  UINT8_C(0x01)
#define TP_HMT_BUTTON_RIGHT UINT8_C(0x02)

#define TP_HMT_USAGE_PAGE_DIGITIZERS 0x0dU
#define TP_HMT_USAGE_PAGE_GENERIC    0x01U
#define TP_HMT_USAGE_PAGE_BUTTON     0x09U
#define TP_HMT_USAGE_FINGER          0x22U
#define TP_HMT_USAGE_CONFIDENCE      0x47U
#define TP_HMT_USAGE_TIP_SWITCH      0x42U
#define TP_HMT_USAGE_CONTACT_ID      0x51U
#define TP_HMT_USAGE_X               0x30U
#define TP_HMT_USAGE_Y               0x31U
#define TP_HMT_USAGE_CONTACT_COUNT   0x54U
#define TP_HMT_USAGE_SCAN_TIME       0x56U

typedef enum tp_hmt_status {
    TP_HMT_OK = 0,
    TP_HMT_EINVAL,
    TP_HMT_EBAD_LAYOUT,
    TP_HMT_EBAD_REPORT,
    TP_HMT_EOVERFLOW
} tp_hmt_status_t;

typedef struct tp_hmt_contact_location {
    uint32_t confidence_bit;
    uint32_t tip_switch_bit;
    uint32_t contact_id_bit;
    uint32_t x_bit;
    uint32_t y_bit;
    uint8_t contact_id_width;
    uint8_t x_width;
    uint8_t y_width;
    uint8_t reserved;
} tp_hmt_contact_location_t;

typedef struct tp_hmt_device {
    uint8_t report_id;
    uint8_t contact_slots;
    uint8_t has_scan_time;
    uint8_t reserved;
    uint32_t payload_bytes;
    uint32_t contact_count_bit;
    uint8_t contact_count_width;
    uint32_t buttons_bit;
    uint8_t buttons_width;
    uint8_t buttons_count;
    uint16_t scan_time_bit;
    tp_hmt_contact_location_t contacts[TP_HMT_MAX_CONTACTS];
} tp_hmt_device_t;

typedef struct tp_hmt_contact {
    uint8_t active;
    uint8_t contact_id;
    uint16_t reserved;
    int32_t x;
    int32_t y;
} tp_hmt_contact_t;

typedef struct tp_hmt_frame {
    uint8_t report_id;
    uint8_t contact_count;
    uint8_t active_count;
    uint8_t buttons;
    uint16_t scan_time;
    uint16_t reserved;
    tp_hmt_contact_t contacts[TP_HMT_MAX_CONTACTS];
} tp_hmt_frame_t;

/* Build locations from an already parsed HID descriptor layout. */
tp_hmt_status_t tp_hmt_configure_layout(const tp_hid_layout_t *layout,
    tp_hmt_device_t *device);

/* Build locations from the Report Descriptor; no hardware access occurs. */
tp_hmt_status_t tp_hmt_configure(const uint8_t *descriptor,
    size_t descriptor_length, tp_hmt_device_t *device);

/* Decode one complete input report including its leading Report ID byte. */
tp_hmt_status_t tp_hmt_decode(const tp_hmt_device_t *device,
    const uint8_t *report, size_t report_length, tp_hmt_frame_t *frame);

/* Select the first active contact for the legacy pointer stream. */
const tp_hmt_contact_t *tp_hmt_primary_contact(const tp_hmt_frame_t *frame);
const char *tp_hmt_status_string(tp_hmt_status_t status);

#ifdef __cplusplus
}
#endif
#endif /* TP_HMT_CORE_H */
