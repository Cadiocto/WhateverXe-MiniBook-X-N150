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
#include "tp_hid_layout.h"

#ifdef _KERNEL
#include <sys/limits.h>
#include <sys/systm.h>
#else
#include <limits.h>
#include <string.h>
#endif

typedef struct tp_hid_global_state {
	uint16_t usage_page;
	int64_t logical_minimum;
	int64_t logical_maximum;
	uint32_t report_size;
	uint32_t report_count;
	uint8_t report_id;
	uint8_t logical_minimum_present;
	uint8_t logical_maximum_present;
	uint8_t reserved;
} tp_hid_global_state_t;

typedef struct tp_hid_local_state {
	tp_hid_usage_t usages[TP_HID_LAYOUT_MAX_LOCAL_USAGES];
	uint16_t usage_count;
	uint16_t pending_minimum;
	uint16_t pending_page;
	uint8_t minimum_pending;
} tp_hid_local_state_t;

typedef struct tp_hid_parser_state {
	tp_hid_global_state_t global;
	tp_hid_global_state_t global_stack[TP_HID_LAYOUT_MAX_GLOBAL_STACK_DEPTH];
	tp_hid_local_state_t local;
	tp_hid_collection_ref_t collections[
	    TP_HID_LAYOUT_MAX_COLLECTION_DEPTH];
	uint8_t collection_depth;
	uint8_t global_stack_depth;
	uint8_t saw_unnumbered_report;
} tp_hid_parser_state_t;

static uint32_t
read_unsigned(const uint8_t *p, uint8_t size)
{
	uint32_t value = 0;
	uint8_t i;

	for (i = 0; i < size; i++)
		value |= (uint32_t)p[i] << (i * 8U);
	return (value);
}

static int64_t
read_signed(uint32_t value, uint8_t size)
{
	uint8_t bits = (uint8_t)(size * 8U);
	uint64_t sign_bit, modulus;

	if (size == 0)
		return (0);
	if (size == 4) {
		if ((value & UINT32_C(0x80000000)) != 0)
			return ((int64_t)value - INT64_C(0x100000000));
		return ((int64_t)value);
	}

	sign_bit = UINT64_C(1) << (bits - 1U);
	if (((uint64_t)value & sign_bit) == 0)
		return ((int64_t)value);
	modulus = UINT64_C(1) << bits;
	return ((int64_t)value - (int64_t)modulus);
}

static void
local_reset(tp_hid_local_state_t *local)
{
	(void) memset(local, 0, sizeof (*local));
}

static tp_hid_layout_error_t
normalize_usage(uint32_t raw, uint8_t size, uint16_t current_page,
    tp_hid_usage_t *usage)
{
	uint32_t page;
	uint32_t id;

	if (usage == NULL || size == 0 || size > 4)
		return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
	if (size == 4) {
		page = raw >> 16;
		id = raw & UINT32_C(0xffff);
	} else {
		page = current_page;
		id = raw;
	}
	if (page > UINT16_MAX || id > UINT16_MAX)
		return (TP_HID_LAYOUT_INVALID_USAGE_PAGE);

	usage->usage_page = (uint16_t)page;
	usage->usage_min = (uint16_t)id;
	usage->usage_max = (uint16_t)id;
	usage->is_range = 0;
	return (TP_HID_LAYOUT_OK);
}

static tp_hid_layout_error_t
local_add_usage(tp_hid_local_state_t *local, uint32_t raw, uint8_t size,
    uint16_t current_page)
{
	tp_hid_usage_t usage;
	tp_hid_layout_error_t error;

	if (local->minimum_pending != 0)
		return (TP_HID_LAYOUT_INCOMPLETE_USAGE_RANGE);
	if (local->usage_count >= TP_HID_LAYOUT_MAX_LOCAL_USAGES)
		return (TP_HID_LAYOUT_TOO_MANY_USAGES);
	error = normalize_usage(raw, size, current_page, &usage);
	if (error != TP_HID_LAYOUT_OK)
		return (error);
	local->usages[local->usage_count++] = usage;
	return (TP_HID_LAYOUT_OK);
}

static tp_hid_layout_error_t
local_add_usage_minimum(tp_hid_local_state_t *local, uint32_t raw,
    uint8_t size, uint16_t current_page)
{
	tp_hid_usage_t usage;
	tp_hid_layout_error_t error;

	if (local->minimum_pending != 0)
		return (TP_HID_LAYOUT_INCOMPLETE_USAGE_RANGE);
	error = normalize_usage(raw, size, current_page, &usage);
	if (error != TP_HID_LAYOUT_OK)
		return (error);
	local->pending_minimum = usage.usage_min;
	local->pending_page = usage.usage_page;
	local->minimum_pending = 1;
	return (TP_HID_LAYOUT_OK);
}

static tp_hid_layout_error_t
local_add_usage_maximum(tp_hid_local_state_t *local, uint32_t raw,
    uint8_t size, uint16_t current_page)
{
	tp_hid_usage_t usage;
	tp_hid_layout_error_t error;

	if (local->minimum_pending == 0)
		return (TP_HID_LAYOUT_INVALID_USAGE_RANGE);
	if (local->usage_count >= TP_HID_LAYOUT_MAX_LOCAL_USAGES)
		return (TP_HID_LAYOUT_TOO_MANY_USAGES);
	error = normalize_usage(raw, size, current_page, &usage);
	if (error != TP_HID_LAYOUT_OK)
		return (error);
	if (usage.usage_page != local->pending_page ||
	    usage.usage_min < local->pending_minimum)
		return (TP_HID_LAYOUT_INVALID_USAGE_RANGE);

	local->usages[local->usage_count].usage_page = local->pending_page;
	local->usages[local->usage_count].usage_min = local->pending_minimum;
	local->usages[local->usage_count].usage_max = usage.usage_min;
	local->usages[local->usage_count].is_range = 1;
	local->usage_count++;
	local->minimum_pending = 0;
	return (TP_HID_LAYOUT_OK);
}

static int
find_report(tp_hid_layout_t *layout, tp_hid_report_type_t type,
    uint8_t report_id)
{
	uint16_t i;

	for (i = 0; i < layout->report_count; i++) {
		if (layout->reports[i].report_type == type &&
		    layout->reports[i].report_id == report_id)
			return ((int)i);
	}
	return (-1);
}

static tp_hid_layout_error_t
get_report(tp_hid_layout_t *layout, tp_hid_report_type_t type,
    uint8_t report_id, uint16_t *index)
{
	int found;

	found = find_report(layout, type, report_id);
	if (found >= 0) {
		*index = (uint16_t)found;
		return (TP_HID_LAYOUT_OK);
	}
	if (layout->report_count >= TP_HID_LAYOUT_MAX_REPORTS)
		return (TP_HID_LAYOUT_TOO_MANY_REPORTS);
	*index = layout->report_count++;
	layout->reports[*index].report_type = type;
	layout->reports[*index].report_id = report_id;
	layout->reports[*index].bit_length = 0;
	return (TP_HID_LAYOUT_OK);
}

static tp_hid_layout_error_t
add_report_id(tp_hid_layout_t *layout, uint8_t report_id)
{
	uint16_t i;

	for (i = 0; i < layout->report_id_count; i++) {
		if (layout->report_ids[i] == report_id)
			return (TP_HID_LAYOUT_OK);
	}
	if (layout->report_id_count >= TP_HID_LAYOUT_MAX_REPORT_IDS)
		return (TP_HID_LAYOUT_TOO_MANY_REPORT_IDS);
	layout->report_ids[layout->report_id_count++] = report_id;
	return (TP_HID_LAYOUT_OK);
}

static tp_hid_layout_error_t
parse_main_report(tp_hid_parser_state_t *state, tp_hid_layout_t *layout,
    tp_hid_report_type_t type, uint32_t flags)
{
	tp_hid_layout_error_t error;
	tp_hid_field_t *field;
	tp_hid_report_t *report;
	uint64_t field_bits, report_bits;
	uint16_t report_index, i;

	if (state->local.minimum_pending != 0)
		return (TP_HID_LAYOUT_INCOMPLETE_USAGE_RANGE);
	if (state->global.report_size == 0 ||
	    state->global.report_size > TP_HID_LAYOUT_MAX_REPORT_SIZE)
		return (TP_HID_LAYOUT_INVALID_REPORT_SIZE);
	if (state->global.report_count == 0 ||
	    state->global.report_count > TP_HID_LAYOUT_MAX_REPORT_COUNT)
		return (TP_HID_LAYOUT_INVALID_REPORT_COUNT);
	if (state->global.logical_minimum_present != 0 &&
	    state->global.logical_maximum_present != 0 &&
	    state->global.logical_minimum > state->global.logical_maximum)
		return (TP_HID_LAYOUT_INVALID_LOGICAL_RANGE);
	if (layout->field_count >= TP_HID_LAYOUT_MAX_FIELDS)
		return (TP_HID_LAYOUT_TOO_MANY_FIELDS);
	if ((uint32_t)layout->usage_count + state->local.usage_count >
	    TP_HID_LAYOUT_MAX_USAGES)
		return (TP_HID_LAYOUT_TOO_MANY_USAGES);

	if (state->global.report_id == 0) {
		state->saw_unnumbered_report = 1;
	} else {
		error = add_report_id(layout, state->global.report_id);
		if (error != TP_HID_LAYOUT_OK)
			return (error);
	}

	error = get_report(layout, type, state->global.report_id, &report_index);
	if (error != TP_HID_LAYOUT_OK)
		return (error);
	report = &layout->reports[report_index];
	field_bits = (uint64_t)state->global.report_size *
	    (uint64_t)state->global.report_count;
	report_bits = (uint64_t)report->bit_length + field_bits;
	if (field_bits == 0 || report_bits >
	    (uint64_t)TP_HID_LAYOUT_MAX_REPORT_BYTES * CHAR_BIT ||
	    report_bits > UINT32_MAX)
		return (TP_HID_LAYOUT_REPORT_TOO_LARGE);

	field = &layout->fields[layout->field_count];
	(void) memset(field, 0, sizeof (*field));
	field->report_type = type;
	field->report_id = state->global.report_id;
	field->usage_page = state->global.usage_page;
	field->bit_offset = report->bit_length;
	field->bit_width = state->global.report_size;
	field->report_count = state->global.report_count;
	field->logical_minimum = state->global.logical_minimum;
	field->logical_maximum = state->global.logical_maximum;
	field->logical_minimum_present =
	    state->global.logical_minimum_present;
	field->logical_maximum_present =
	    state->global.logical_maximum_present;
	field->is_signed = (state->global.logical_minimum < 0);
	field->main_item_flags = flags;
	field->is_constant = (uint8_t)((flags & UINT32_C(0x01)) != 0);
	field->is_variable = (uint8_t)((flags & UINT32_C(0x02)) != 0);
	field->is_relative = (uint8_t)((flags & UINT32_C(0x04)) != 0);
	field->usage_first = layout->usage_count;
	field->usage_count = state->local.usage_count;
	field->collection_depth = state->collection_depth;
	for (i = 0; i < state->collection_depth; i++)
		field->collection_path[i] = state->collections[i];
	for (i = 0; i < state->local.usage_count; i++)
		layout->usages[layout->usage_count++] = state->local.usages[i];

	report->bit_length = (uint32_t)report_bits;
	layout->field_count++;
	return (TP_HID_LAYOUT_OK);
}

static tp_hid_layout_error_t
parse_collection(tp_hid_parser_state_t *state, uint32_t collection_type)
{
	tp_hid_collection_ref_t *collection;

	if (state->local.minimum_pending != 0)
		return (TP_HID_LAYOUT_INCOMPLETE_USAGE_RANGE);
	if (state->collection_depth >= TP_HID_LAYOUT_MAX_COLLECTION_DEPTH)
		return (TP_HID_LAYOUT_COLLECTION_OVERFLOW);

	collection = &state->collections[state->collection_depth];
	(void) memset(collection, 0, sizeof (*collection));
	collection->collection_type = (uint8_t)collection_type;
	if (state->local.usage_count != 0) {
		collection->usage_page = state->local.usages[0].usage_page;
		collection->usage_min = state->local.usages[0].usage_min;
		collection->usage_max = state->local.usages[0].usage_max;
		collection->is_usage_range = state->local.usages[0].is_range;
	}
	state->collection_depth++;
	return (TP_HID_LAYOUT_OK);
}

static tp_hid_layout_error_t
parse_descriptor(const uint8_t *descriptor, size_t length,
    tp_hid_layout_t *layout)
{
	tp_hid_parser_state_t state;
	tp_hid_layout_error_t error = TP_HID_LAYOUT_OK;
	size_t offset = 0;

	(void) memset(&state, 0, sizeof (state));
	while (offset < length) {
		uint8_t prefix, size_code, size, type, tag;
		uint32_t value = 0;
		const uint8_t *data;

		if (layout->item_count >= TP_HID_LAYOUT_MAX_ITEMS)
			return (TP_HID_LAYOUT_TOO_MANY_ITEMS);
		layout->item_count++;
		prefix = descriptor[offset++];

		if (prefix == UINT8_C(0xfe)) {
			uint8_t long_length;

			if (length - offset < 2)
				return (TP_HID_LAYOUT_TRUNCATED_LONG_ITEM);
			long_length = descriptor[offset];
			offset += 2; /* length and long-item tag */
			if ((size_t)long_length > length - offset)
				return (TP_HID_LAYOUT_TRUNCATED_LONG_ITEM);
			offset += long_length;
			continue;
		}

		size_code = (uint8_t)(prefix & UINT8_C(0x03));
		size = (size_code == 3) ? 4 : size_code;
		type = (uint8_t)((prefix >> 2) & UINT8_C(0x03));
		tag = (uint8_t)(prefix >> 4);
		if ((size_t)size > length - offset)
			return (TP_HID_LAYOUT_TRUNCATED_SHORT_ITEM);
		data = &descriptor[offset];
		value = read_unsigned(data, size);
		offset += size;

		switch (type) {
		case 0: /* Main */
			switch (tag) {
			case 8: /* Input */
				if (size == 0 || size > 2)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				error = parse_main_report(&state, layout,
				    TP_HID_REPORT_INPUT, value);
				local_reset(&state.local);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 9: /* Output */
				if (size == 0 || size > 2)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				error = parse_main_report(&state, layout,
				    TP_HID_REPORT_OUTPUT, value);
				local_reset(&state.local);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 10: /* Collection */
				if (size != 1)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				error = parse_collection(&state, value);
				local_reset(&state.local);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 11: /* Feature */
				if (size == 0 || size > 2)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				error = parse_main_report(&state, layout,
				    TP_HID_REPORT_FEATURE, value);
				local_reset(&state.local);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 12: /* End Collection */
				if (size != 0)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				if (state.collection_depth == 0)
					return (TP_HID_LAYOUT_COLLECTION_UNDERFLOW);
				state.collection_depth--;
				local_reset(&state.local);
				break;
			default:
				return (TP_HID_LAYOUT_UNSUPPORTED_ITEM);
			}
			break;

		case 1: /* Global */
			switch (tag) {
			case 0: /* Usage Page */
				if (size == 0 || value > UINT16_MAX)
					return (TP_HID_LAYOUT_INVALID_USAGE_PAGE);
				state.global.usage_page = (uint16_t)value;
				break;
			case 1: /* Logical Minimum: always signed */
				if (size == 0)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				state.global.logical_minimum = read_signed(value, size);
				state.global.logical_minimum_present = 1;
				break;
			case 2: /* Logical Maximum follows Logical Minimum signedness */
				if (size == 0)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				state.global.logical_maximum =
				    (state.global.logical_minimum < 0) ?
				    read_signed(value, size) : (int64_t)value;
				state.global.logical_maximum_present = 1;
				break;
			case 3: /* Physical Minimum: parsed but not needed by pointer layout */
			case 4: /* Physical Maximum */
			case 5: /* Unit Exponent */
			case 6: /* Unit */
				if (size == 0 || size > 4)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				break;
			case 7: /* Report Size */
				if (size == 0 || value > UINT32_MAX)
					return (TP_HID_LAYOUT_INVALID_REPORT_SIZE);
				state.global.report_size = value;
				break;
			case 8: /* Report ID */
				if (size != 1 || value == 0 || value > UINT8_MAX)
					return (TP_HID_LAYOUT_INVALID_REPORT_ID);
				state.global.report_id = (uint8_t)value;
				layout->uses_report_ids = 1;
				error = add_report_id(layout, state.global.report_id);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 9: /* Report Count */
				if (size == 0 || value > UINT32_MAX)
					return (TP_HID_LAYOUT_INVALID_REPORT_COUNT);
				state.global.report_count = value;
				break;
			case 10: /* Push */
				if (size != 0)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				if (state.global_stack_depth >=
				    TP_HID_LAYOUT_MAX_GLOBAL_STACK_DEPTH)
					return (TP_HID_LAYOUT_GLOBAL_STACK_OVERFLOW);
				state.global_stack[state.global_stack_depth++] =
				    state.global;
				break;
			case 11: /* Pop */
				if (size != 0)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				if (state.global_stack_depth == 0)
					return (TP_HID_LAYOUT_GLOBAL_STACK_UNDERFLOW);
				state.global =
				    state.global_stack[--state.global_stack_depth];
				break;
			default:
				return (TP_HID_LAYOUT_UNSUPPORTED_ITEM);
			}
			break;

		case 2: /* Local */
			switch (tag) {
			case 0: /* Usage */
				error = local_add_usage(&state.local, value, size,
				    state.global.usage_page);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 1: /* Usage Minimum */
				error = local_add_usage_minimum(&state.local, value,
				    size, state.global.usage_page);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 2: /* Usage Maximum */
				error = local_add_usage_maximum(&state.local, value,
				    size, state.global.usage_page);
				if (error != TP_HID_LAYOUT_OK)
					return (error);
				break;
			case 3: /* Designator Index */
			case 4: /* Designator Minimum */
			case 5: /* Designator Maximum */
			case 7: /* String Index */
			case 8: /* String Minimum */
			case 9: /* String Maximum */
				if (size > 4)
					return (TP_HID_LAYOUT_INVALID_ITEM_SIZE);
				break;
			default:
				return (TP_HID_LAYOUT_UNSUPPORTED_ITEM);
			}
			break;

		default:
			return (TP_HID_LAYOUT_UNSUPPORTED_ITEM);
		}
	}

	if (state.local.minimum_pending != 0)
		return (TP_HID_LAYOUT_INCOMPLETE_USAGE_RANGE);
	if (state.collection_depth != 0)
		return (TP_HID_LAYOUT_UNCLOSED_COLLECTION);
	if (state.global_stack_depth != 0)
		return (TP_HID_LAYOUT_UNCLOSED_GLOBAL_STACK);
	if (layout->uses_report_ids != 0 && state.saw_unnumbered_report != 0)
		return (TP_HID_LAYOUT_MIXED_REPORT_IDS);
	if (layout->field_count == 0 || layout->report_count == 0)
		return (TP_HID_LAYOUT_EMPTY_DESCRIPTOR);

	return (TP_HID_LAYOUT_OK);
}

tp_hid_layout_error_t
tp_hid_layout_parse(const uint8_t *descriptor, size_t descriptor_length,
    tp_hid_layout_t *layout)
{
	tp_hid_layout_error_t error;

	if (layout == NULL)
		return (TP_HID_LAYOUT_EINVAL);
	(void) memset(layout, 0, sizeof (*layout));
	if (descriptor == NULL || descriptor_length == 0)
		return (TP_HID_LAYOUT_EINVAL);
	if (descriptor_length > TP_HID_LAYOUT_MAX_DESCRIPTOR_SIZE)
		return (TP_HID_LAYOUT_DESCRIPTOR_TOO_LARGE);

	error = parse_descriptor(descriptor, descriptor_length, layout);
	if (error != TP_HID_LAYOUT_OK)
		(void) memset(layout, 0, sizeof (*layout));
	return (error);
}

const char *
tp_hid_layout_error_string(tp_hid_layout_error_t error)
{
	switch (error) {
	case TP_HID_LAYOUT_OK: return ("ok");
	case TP_HID_LAYOUT_EINVAL: return ("invalid argument");
	case TP_HID_LAYOUT_DESCRIPTOR_TOO_LARGE: return ("descriptor too large");
	case TP_HID_LAYOUT_TOO_MANY_ITEMS: return ("too many descriptor items");
	case TP_HID_LAYOUT_TRUNCATED_SHORT_ITEM: return ("truncated short item");
	case TP_HID_LAYOUT_TRUNCATED_LONG_ITEM: return ("truncated long item");
	case TP_HID_LAYOUT_UNSUPPORTED_ITEM: return ("unsupported or reserved item");
	case TP_HID_LAYOUT_INVALID_ITEM_SIZE: return ("invalid item size");
	case TP_HID_LAYOUT_INVALID_USAGE_PAGE: return ("invalid usage page");
	case TP_HID_LAYOUT_INVALID_REPORT_ID: return ("invalid report ID");
	case TP_HID_LAYOUT_TOO_MANY_REPORT_IDS: return ("too many report IDs");
	case TP_HID_LAYOUT_MIXED_REPORT_IDS: return ("mixed numbered and unnumbered reports");
	case TP_HID_LAYOUT_INVALID_REPORT_SIZE: return ("invalid report size");
	case TP_HID_LAYOUT_INVALID_REPORT_COUNT: return ("invalid report count");
	case TP_HID_LAYOUT_REPORT_TOO_LARGE: return ("report payload too large");
	case TP_HID_LAYOUT_TOO_MANY_REPORTS: return ("too many reports");
	case TP_HID_LAYOUT_TOO_MANY_FIELDS: return ("too many fields");
	case TP_HID_LAYOUT_TOO_MANY_USAGES: return ("too many usages");
	case TP_HID_LAYOUT_INVALID_USAGE_RANGE: return ("invalid usage range");
	case TP_HID_LAYOUT_INCOMPLETE_USAGE_RANGE: return ("incomplete usage range");
	case TP_HID_LAYOUT_COLLECTION_UNDERFLOW: return ("collection stack underflow");
	case TP_HID_LAYOUT_COLLECTION_OVERFLOW: return ("collection depth exceeded");
	case TP_HID_LAYOUT_UNCLOSED_COLLECTION: return ("unclosed collection");
	case TP_HID_LAYOUT_GLOBAL_STACK_OVERFLOW: return ("global PUSH stack overflow");
	case TP_HID_LAYOUT_GLOBAL_STACK_UNDERFLOW: return ("global POP stack underflow");
	case TP_HID_LAYOUT_UNCLOSED_GLOBAL_STACK: return ("unclosed global PUSH stack");
	case TP_HID_LAYOUT_INVALID_LOGICAL_RANGE: return ("invalid logical range");
	case TP_HID_LAYOUT_EMPTY_DESCRIPTOR: return ("descriptor has no report fields");
	default: return ("unknown HID layout error");
	}
}
