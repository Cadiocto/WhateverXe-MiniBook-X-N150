/*
 * CDDL HEADER START
 *
 * The contents of this file are subject to the terms of the
 * Common Development and Distribution License (the "License").
 * You may not use this file except in compliance with the License.
 *
 * You can obtain a copy of the License at usr/src/OPENSOLARIS.LICENSE
 * or http://www.opensolaris.org/os/licensing.
 * See the License for the specific language governing permissions
 * and limitations under the License.
 *
 * When distributing Covered Code, include this CDDL HEADER in each
 * file and include the License file at usr/src/OPENSOLARIS.LICENSE.
 *
 * CDDL HEADER END
 */

#include "tp_hid_field.h"

#ifdef _KERNEL
#include <sys/null.h>
#include <sys/stdint.h>
#else
#include <limits.h>
#endif

int
tp_hid_field_extract(const uint8_t *report, size_t report_len,
    size_t bit_offset, uint8_t bit_width, int is_signed, int64_t *value)
{
	uint64_t raw = 0;
	size_t total_bits;
	uint8_t bit;
	int64_t decoded;

	if (report == NULL || value == NULL || bit_width == 0 ||
	    bit_width > 32 || (is_signed != 0 && is_signed != 1))
		return (TP_HID_FIELD_INVALID_ARGUMENT);

	if (report_len > ((size_t)-1) / 8U ||
	    bit_offset > ((size_t)-1) - bit_width)
		return (TP_HID_FIELD_OFFSET_OVERFLOW);

	/* HID reports are defined in 8-bit octets. */
	total_bits = report_len * 8U;
	if (bit_offset > total_bits ||
	    (size_t)bit_width > total_bits - bit_offset)
		return (TP_HID_FIELD_TRUNCATED_REPORT);

	for (bit = 0; bit < bit_width; bit++) {
		size_t source_bit = bit_offset + bit;
		uint64_t set = (report[source_bit / 8U] >>
		    (source_bit % 8U)) & 1U;

		raw |= set << bit;
	}

	decoded = (int64_t)raw;
	if (is_signed &&
	    (raw & (1ULL << (bit_width - 1))) != 0)
		decoded -= (int64_t)(1ULL << bit_width);

	*value = decoded;
	return (TP_HID_FIELD_OK);
}


static int
field_usage_bounds_valid(const tp_hid_layout_t *layout,
    const tp_hid_field_t *field)
{
    if (layout == NULL || field == NULL || field->usage_count == 0 ||
        field->usage_first > layout->usage_count ||
        field->usage_count > layout->usage_count - field->usage_first)
        return (0);
    return (1);
}

int
 tp_hid_field_variable_usage(const tp_hid_layout_t *layout,
    const tp_hid_field_t *field, uint32_t element_index,
    uint16_t *usage_page, uint16_t *usage)
{
    uint32_t remaining = element_index;
    uint16_t i, last_page = 0, last_usage = 0;

    if (!field_usage_bounds_valid(layout, field) || usage_page == NULL ||
        usage == NULL || field->is_variable == 0 ||
        element_index >= field->report_count)
        return (TP_HID_FIELD_INVALID_ARGUMENT);

    for (i = 0; i < field->usage_count; i++) {
        const tp_hid_usage_t *entry =
            &layout->usages[field->usage_first + i];
        uint32_t span = (uint32_t)entry->usage_max -
            (uint32_t)entry->usage_min + 1U;

        last_page = entry->usage_page;
        last_usage = entry->usage_max;
        if (remaining < span) {
            *usage_page = entry->usage_page;
            *usage = (uint16_t)(entry->usage_min + remaining);
            return (TP_HID_FIELD_OK);
        }
        remaining -= span;
    }

    /* HID repeats the final declared Usage for remaining Variable elements. */
    *usage_page = last_page;
    *usage = last_usage;
    return (TP_HID_FIELD_OK);
}

int
 tp_hid_field_array_usage(const tp_hid_layout_t *layout,
    const tp_hid_field_t *field, int64_t value,
    uint16_t *usage_page, uint16_t *usage)
{
    uint16_t i;

    if (!field_usage_bounds_valid(layout, field) || usage_page == NULL ||
        usage == NULL || field->is_variable != 0)
        return (TP_HID_FIELD_INVALID_ARGUMENT);
    if (value < 0 || value > UINT16_MAX)
        return (TP_HID_FIELD_USAGE_NOT_FOUND);

    for (i = 0; i < field->usage_count; i++) {
        const tp_hid_usage_t *entry =
            &layout->usages[field->usage_first + i];
        if (value >= entry->usage_min && value <= entry->usage_max) {
            *usage_page = entry->usage_page;
            *usage = (uint16_t)value;
            return (TP_HID_FIELD_OK);
        }
    }
    return (TP_HID_FIELD_USAGE_NOT_FOUND);
}
