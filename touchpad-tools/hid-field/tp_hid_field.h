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

#ifndef TP_HID_FIELD_H
#define TP_HID_FIELD_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum tp_hid_field_result {
	TP_HID_FIELD_OK = 0,
	TP_HID_FIELD_INVALID_ARGUMENT = 1,
	TP_HID_FIELD_TRUNCATED_REPORT = 2,
	TP_HID_FIELD_OFFSET_OVERFLOW = 3
};

/*
 * Extract one HID report field from a byte buffer.
 *
 * bit_offset is zero-based from the first bit of the supplied report payload.
 * HID fields are packed least-significant-bit first within each byte. A
 * report-ID prefix, when present, must either be included in bit_offset or
 * removed by the caller before invoking this routine.
 *
 * bit_width must be in [1, 32]. If is_signed is non-zero, the field is
 * sign-extended from bit_width. The result is returned as int64_t so all
 * unsigned 32-bit values remain representable.
 *
 * On failure, *value is left unchanged. This routine does not interpret HID
 * usages, collections, contact IDs, or button mappings; the descriptor layer
 * supplies the field layout.
 */
int tp_hid_field_extract(const uint8_t *report, size_t report_len,
    size_t bit_offset, uint8_t bit_width, int is_signed, int64_t *value);

#ifdef __cplusplus
}
#endif

#endif /* TP_HID_FIELD_H */
