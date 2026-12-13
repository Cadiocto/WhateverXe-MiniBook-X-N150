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

#include <limits.h>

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

	if (report_len > SIZE_MAX / CHAR_BIT ||
	    bit_offset > SIZE_MAX - bit_width)
		return (TP_HID_FIELD_OFFSET_OVERFLOW);

	total_bits = report_len * CHAR_BIT;
	if (bit_offset > total_bits ||
	    (size_t)bit_width > total_bits - bit_offset)
		return (TP_HID_FIELD_TRUNCATED_REPORT);

	for (bit = 0; bit < bit_width; bit++) {
		size_t source_bit = bit_offset + bit;
		uint64_t set = (report[source_bit / CHAR_BIT] >>
		    (source_bit % CHAR_BIT)) & 1U;

		raw |= set << bit;
	}

	decoded = (int64_t)raw;
	if (is_signed &&
	    (raw & (UINT64_C(1) << (bit_width - 1))) != 0)
		decoded -= (int64_t)(UINT64_C(1) << bit_width);

	*value = decoded;
	return (TP_HID_FIELD_OK);
}
