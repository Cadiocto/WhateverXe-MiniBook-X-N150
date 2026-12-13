#include "tp_pointer_core.h"

#include <assert.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>

static void
expect_event(const tp_pointer_event_t *events, size_t count, size_t index,
    tp_pointer_event_type_t type, int32_t value)
{
	assert(index < count);
	assert(events[index].type == type);
	assert(events[index].value == value);
}

static void
test_relative_motion_and_contact_baseline(void)
{
	tp_pointer_state_t state;
	tp_pointer_event_t events[TP_POINTER_MAX_EVENTS];
	tp_pointer_sample_t sample = { 1, 100, 200, 0 };
	size_t count;

	tp_pointer_init(&state);
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 0); /* first contact sample is baseline only */

	sample.x = 112;
	sample.y = 191;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 2);
	expect_event(events, count, 0, TP_POINTER_EVENT_REL_X, 12);
	expect_event(events, count, 1, TP_POINTER_EVENT_REL_Y, -9);

	/* Stationary contact creates no repeated motion. */
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 0);

	/* Lift and re-touch: the new contact establishes a fresh baseline. */
	sample.contact_present = 0;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 0);
	sample.contact_present = 1;
	sample.x = 500;
	sample.y = 600;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 0);
	sample.x = 506;
	sample.y = 601;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 2);
	expect_event(events, count, 0, TP_POINTER_EVENT_REL_X, 6);
	expect_event(events, count, 1, TP_POINTER_EVENT_REL_Y, 1);
}

static void
test_button_edges_and_no_duplicates(void)
{
	tp_pointer_state_t state;
	tp_pointer_event_t events[TP_POINTER_MAX_EVENTS];
	tp_pointer_sample_t sample = { 0, 0, 0, 0 };
	size_t count;

	tp_pointer_init(&state);
	sample.buttons = TP_POINTER_BUTTON_LEFT;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 1);
	expect_event(events, count, 0, TP_POINTER_EVENT_BUTTON_LEFT, 1);

	/* Repeated report with the same held button must not duplicate press. */
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 0);

	sample.buttons = TP_POINTER_BUTTON_LEFT | TP_POINTER_BUTTON_RIGHT;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 1);
	expect_event(events, count, 0, TP_POINTER_EVENT_BUTTON_RIGHT, 1);

	sample.buttons = TP_POINTER_BUTTON_LEFT;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 1);
	expect_event(events, count, 0, TP_POINTER_EVENT_BUTTON_RIGHT, 0);

	sample.buttons = 0;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 1);
	expect_event(events, count, 0, TP_POINTER_EVENT_BUTTON_LEFT, 0);

	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 0);
}

static void
test_motion_and_buttons_are_atomic_on_small_event_buffer(void)
{
	tp_pointer_state_t state, before;
	tp_pointer_event_t events[TP_POINTER_MAX_EVENTS];
	tp_pointer_sample_t sample = { 1, 100, 200, 0 };
	size_t count;

	tp_pointer_init(&state);
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	sample.x = 101;
	sample.y = 202;
	sample.buttons = TP_POINTER_BUTTON_LEFT | TP_POINTER_BUTTON_RIGHT;
	before = state;
	assert(tp_pointer_feed(&state, &sample, events, 3, &count) == ENOSPC);
	assert(count == 0);
	assert(memcmp(&state, &before, sizeof (state)) == 0);

	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 4);
	expect_event(events, count, 0, TP_POINTER_EVENT_REL_X, 1);
	expect_event(events, count, 1, TP_POINTER_EVENT_REL_Y, 2);
	expect_event(events, count, 2, TP_POINTER_EVENT_BUTTON_LEFT, 1);
	expect_event(events, count, 3, TP_POINTER_EVENT_BUTTON_RIGHT, 1);
}

static void
test_invalid_samples_and_overflow_do_not_mutate_state(void)
{
	tp_pointer_state_t state, before;
	tp_pointer_event_t events[TP_POINTER_MAX_EVENTS];
	tp_pointer_sample_t sample = { 1, 10, 20, 0 };
	size_t count;

	tp_pointer_init(&state);
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	before = state;

	sample.buttons = UINT8_C(0x80);
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == EINVAL);
	assert(count == 0);
	assert(memcmp(&state, &before, sizeof (state)) == 0);

	sample.buttons = 0;
	sample.contact_present = 2;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == EINVAL);
	assert(memcmp(&state, &before, sizeof (state)) == 0);

	sample.contact_present = 1;
	sample.x = INT32_MAX;
	sample.y = 20;
	before.last_x = INT32_MIN;
	state = before;
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == EOVERFLOW);
	assert(count == 0);
	assert(memcmp(&state, &before, sizeof (state)) == 0);
}

static void
test_reset_is_atomic_when_event_buffer_is_too_small(void)
{
	tp_pointer_state_t state, before;
	tp_pointer_event_t events[TP_POINTER_RESET_MAX_EVENTS];
	tp_pointer_sample_t sample = { 1, 25, 30,
	    TP_POINTER_BUTTON_LEFT | TP_POINTER_BUTTON_RIGHT };
	size_t count;

	tp_pointer_init(&state);
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	before = state;
	assert(tp_pointer_reset(&state, events, 1, &count) == ENOSPC);
	assert(count == 0);
	assert(memcmp(&state, &before, sizeof (state)) == 0);
	assert(tp_pointer_reset(&state, events, TP_POINTER_RESET_MAX_EVENTS,
	    &count) == 0);
	assert(count == 2);
}

static void
test_reset_releases_held_buttons(void)
{
	tp_pointer_state_t state;
	tp_pointer_event_t events[TP_POINTER_RESET_MAX_EVENTS];
	tp_pointer_sample_t sample = { 1, 100, 100,
	    TP_POINTER_BUTTON_LEFT | TP_POINTER_BUTTON_RIGHT };
	size_t count;

	tp_pointer_init(&state);
	assert(tp_pointer_feed(&state, &sample, events,
	    TP_POINTER_MAX_EVENTS, &count) == 0);
	assert(count == 2);

	assert(tp_pointer_reset(&state, events, TP_POINTER_RESET_MAX_EVENTS,
	    &count) == 0);
	assert(count == 2);
	expect_event(events, count, 0, TP_POINTER_EVENT_BUTTON_LEFT, 0);
	expect_event(events, count, 1, TP_POINTER_EVENT_BUTTON_RIGHT, 0);
	assert(state.buttons == 0);
	assert(state.have_position == 0);

	assert(tp_pointer_reset(&state, events, TP_POINTER_RESET_MAX_EVENTS,
	    &count) == 0);
	assert(count == 0);
}

int
main(void)
{
	test_relative_motion_and_contact_baseline();
	test_button_edges_and_no_duplicates();
	test_motion_and_buttons_are_atomic_on_small_event_buffer();
	test_invalid_samples_and_overflow_do_not_mutate_state();
	test_reset_is_atomic_when_event_buffer_is_too_small();
	test_reset_releases_held_buttons();
	(void) puts("TP_POINTER_CORE_TESTS=PASS");
	return (0);
}
