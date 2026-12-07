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
#ifndef TP_HID_LAYOUT_H
#define TP_HID_LAYOUT_H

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

/* Hard bounds: all storage is caller-owned and statically sized. */
#define TP_HID_LAYOUT_MAX_DESCRIPTOR_SIZE 4096U
#define TP_HID_LAYOUT_MAX_ITEMS 1024U
#define TP_HID_LAYOUT_MAX_FIELDS 128U
#define TP_HID_LAYOUT_MAX_USAGES 256U
#define TP_HID_LAYOUT_MAX_LOCAL_USAGES 64U
#define TP_HID_LAYOUT_MAX_REPORT_IDS 32U
#define TP_HID_LAYOUT_MAX_REPORTS (TP_HID_LAYOUT_MAX_REPORT_IDS * 3U)
#define TP_HID_LAYOUT_MAX_COLLECTION_DEPTH 8U
#define TP_HID_LAYOUT_MAX_GLOBAL_STACK_DEPTH 8U
#define TP_HID_LAYOUT_MAX_REPORT_BYTES 1024U
#define TP_HID_LAYOUT_MAX_REPORT_COUNT 256U
#define TP_HID_LAYOUT_MAX_REPORT_SIZE 32U

typedef enum tp_hid_report_type {
	TP_HID_REPORT_INPUT = 1,
	TP_HID_REPORT_OUTPUT = 2,
	TP_HID_REPORT_FEATURE = 3
} tp_hid_report_type_t;

typedef enum tp_hid_layout_error {
	TP_HID_LAYOUT_OK = 0,
	TP_HID_LAYOUT_EINVAL,
	TP_HID_LAYOUT_DESCRIPTOR_TOO_LARGE,
	TP_HID_LAYOUT_TOO_MANY_ITEMS,
	TP_HID_LAYOUT_TRUNCATED_SHORT_ITEM,
	TP_HID_LAYOUT_TRUNCATED_LONG_ITEM,
	TP_HID_LAYOUT_UNSUPPORTED_ITEM,
	TP_HID_LAYOUT_INVALID_ITEM_SIZE,
	TP_HID_LAYOUT_INVALID_USAGE_PAGE,
	TP_HID_LAYOUT_INVALID_REPORT_ID,
	TP_HID_LAYOUT_TOO_MANY_REPORT_IDS,
	TP_HID_LAYOUT_MIXED_REPORT_IDS,
	TP_HID_LAYOUT_INVALID_REPORT_SIZE,
	TP_HID_LAYOUT_INVALID_REPORT_COUNT,
	TP_HID_LAYOUT_REPORT_TOO_LARGE,
	TP_HID_LAYOUT_TOO_MANY_REPORTS,
	TP_HID_LAYOUT_TOO_MANY_FIELDS,
	TP_HID_LAYOUT_TOO_MANY_USAGES,
	TP_HID_LAYOUT_INVALID_USAGE_RANGE,
	TP_HID_LAYOUT_INCOMPLETE_USAGE_RANGE,
	TP_HID_LAYOUT_COLLECTION_UNDERFLOW,
	TP_HID_LAYOUT_COLLECTION_OVERFLOW,
	TP_HID_LAYOUT_UNCLOSED_COLLECTION,
	TP_HID_LAYOUT_GLOBAL_STACK_OVERFLOW,
	TP_HID_LAYOUT_GLOBAL_STACK_UNDERFLOW,
	TP_HID_LAYOUT_UNCLOSED_GLOBAL_STACK,
	TP_HID_LAYOUT_INVALID_LOGICAL_RANGE,
	TP_HID_LAYOUT_EMPTY_DESCRIPTOR
} tp_hid_layout_error_t;

typedef struct tp_hid_usage {
	uint16_t usage_page;
	uint16_t usage_min;
	uint16_t usage_max;
	uint8_t is_range;
} tp_hid_usage_t;

typedef struct tp_hid_collection_ref {
	uint16_t usage_page;
	uint16_t usage_min;
	uint16_t usage_max;
	uint8_t collection_type;
	uint8_t is_usage_range;
} tp_hid_collection_ref_t;

typedef struct tp_hid_field {
	tp_hid_report_type_t report_type;
	uint8_t report_id;
	uint16_t usage_page;
	uint32_t bit_offset;
	uint32_t bit_width;
	uint32_t report_count;
	int64_t logical_minimum;
	int64_t logical_maximum;
	uint32_t main_item_flags;
	uint16_t usage_first;
	uint16_t usage_count;
	uint8_t logical_minimum_present;
	uint8_t logical_maximum_present;
	uint8_t is_signed;
	uint8_t is_constant;
	uint8_t is_variable;
	uint8_t is_relative;
	uint8_t collection_depth;
	uint8_t reserved;
	tp_hid_collection_ref_t collection_path[
	    TP_HID_LAYOUT_MAX_COLLECTION_DEPTH];
} tp_hid_field_t;

typedef struct tp_hid_report {
	tp_hid_report_type_t report_type;
	uint8_t report_id;
	uint8_t reserved[3];
	uint32_t bit_length;
} tp_hid_report_t;

typedef struct tp_hid_layout {
	uint16_t field_count;
	uint16_t usage_count;
	uint16_t report_count;
	uint16_t report_id_count;
	uint16_t item_count;
	uint8_t uses_report_ids;
	uint8_t reserved;
	uint8_t report_ids[TP_HID_LAYOUT_MAX_REPORT_IDS];
	tp_hid_field_t fields[TP_HID_LAYOUT_MAX_FIELDS];
	tp_hid_usage_t usages[TP_HID_LAYOUT_MAX_USAGES];
	tp_hid_report_t reports[TP_HID_LAYOUT_MAX_REPORTS];
} tp_hid_layout_t;

/*
 * Parse a HID Report Descriptor into a bounded layout.
 *
 * bit_offset is measured from the first bit of the report payload. The
 * optional Report ID prefix byte is not included; report_id is a separate
 * layout key. Multiple Main Items with the same report type and ID share one
 * accumulating payload bit offset.
 *
 * The parser owns no heap memory. On any failure, *layout is fully zeroed.
 * Long Items are skipped only after their complete length has been checked.
 * Report Size is limited to 32 bits to match tp_hid_field_extract().
 */
tp_hid_layout_error_t tp_hid_layout_parse(const uint8_t *descriptor,
    size_t descriptor_length, tp_hid_layout_t *layout);

const char *tp_hid_layout_error_string(tp_hid_layout_error_t error);

#ifdef __cplusplus
}
#endif

#endif /* TP_HID_LAYOUT_H */
