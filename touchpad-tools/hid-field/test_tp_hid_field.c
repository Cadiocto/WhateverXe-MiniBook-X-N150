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

#include <stdio.h>
#include <stdint.h>
#include <stddef.h>

static int
check(const char *name, int actual, int expected)
{
	if (actual != expected) {
		(void) fprintf(stderr, "%s: got %d expected %d\n",
		    name, actual, expected);
		return (1);
	}
	return (0);
}

static int
check_value(const char *name, int64_t actual, int64_t expected)
{
	if (actual != expected) {
		(void) fprintf(stderr, "%s: got %lld expected %lld\n", name,
		    (long long)actual, (long long)expected);
		return (1);
	}
	return (0);
}

int
main(void)
{
	static const uint8_t packed[] = { 0xd6, 0x2b, 0x00, 0x00 };
	static const uint8_t signed_nibble[] = { 0x0d };
	static const uint8_t all_ones[] = { 0xff, 0xff, 0xff, 0xff };
	int failures = 0;
	int64_t value;
	int rc;

	value = -999;
	rc = tp_hid_field_extract(packed, sizeof (packed), 0, 8, 0,
	    &value);
	failures += check("byte status", rc, TP_HID_FIELD_OK);
	failures += check_value("byte value", value, 0xd6);

	value = -999;
	rc = tp_hid_field_extract(packed, sizeof (packed), 5, 5, 0,
	    &value);
	failures += check("cross-byte status", rc, TP_HID_FIELD_OK);
	failures += check_value("cross-byte value", value, 30);

	value = -999;
	rc = tp_hid_field_extract(signed_nibble, sizeof (signed_nibble),
	    0, 4, 1, &value);
	failures += check("signed nibble status", rc, TP_HID_FIELD_OK);
	failures += check_value("signed nibble value", value, -3);

	value = -999;
	rc = tp_hid_field_extract(all_ones, sizeof (all_ones), 0, 32, 0,
	    &value);
	failures += check("unsigned 32 status", rc, TP_HID_FIELD_OK);
	failures += check_value("unsigned 32 value", value,
	    INT64_C(4294967295));

	value = -999;
	rc = tp_hid_field_extract(all_ones, sizeof (all_ones), 0, 32, 1,
	    &value);
	failures += check("signed 32 status", rc, TP_HID_FIELD_OK);
	failures += check_value("signed 32 value", value, -1);

	value = 12345;
	rc = tp_hid_field_extract(packed, 1, 7, 2, 0, &value);
	failures += check("truncated report", rc,
	    TP_HID_FIELD_TRUNCATED_REPORT);
	failures += check_value("failure preserves output", value, 12345);

	value = 12345;
	rc = tp_hid_field_extract(packed, sizeof (packed), 0, 0, 0,
	    &value);
	failures += check("zero width", rc, TP_HID_FIELD_INVALID_ARGUMENT);
	failures += check_value("invalid width preserves output", value, 12345);

	value = 12345;
	rc = tp_hid_field_extract(packed, sizeof (packed), 0, 33, 0,
	    &value);
	failures += check("oversized width", rc,
	    TP_HID_FIELD_INVALID_ARGUMENT);

	value = 12345;
	rc = tp_hid_field_extract(packed, sizeof (packed), SIZE_MAX, 2, 0,
	    &value);
	failures += check("offset overflow", rc,
	    TP_HID_FIELD_OFFSET_OVERFLOW);

	value = 12345;
	rc = tp_hid_field_extract(NULL, sizeof (packed), 0, 1, 0,
	    &value);
	failures += check("null report", rc, TP_HID_FIELD_INVALID_ARGUMENT);
	failures += check_value("null report preserves output", value, 12345);

	if (failures != 0) {
		(void) fprintf(stderr, "TP_HID_FIELD_TESTS=FAIL count=%d\n",
		    failures);
		return (1);
	}

	(void) puts("TP_HID_FIELD_TESTS=PASS");
	(void) puts("BIT_ORDER=PASS");
	(void) puts("SIGNED_AND_UNSIGNED=PASS");
	(void) puts("TRUNCATION_GUARD=PASS");
	(void) puts("FAILURE_OUTPUT_PRESERVATION=PASS");
	return (0);
}
