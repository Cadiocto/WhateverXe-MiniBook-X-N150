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
#include "tp_pointer_core.h"

#ifdef _KERNEL
#include <sys/errno.h>
#include <sys/limits.h>
#include <sys/systm.h>
#else
#include <errno.h>
#include <limits.h>
#endif

static int
add_event(tp_pointer_event_t *events, size_t *count,
    tp_pointer_event_type_t type, int32_t value)
{
	if (*count >= TP_POINTER_MAX_EVENTS)
		return (EOVERFLOW);
	events[*count].type = type;
	events[*count].value = value;
	(*count)++;
	return (0);
}

void
tp_pointer_init(tp_pointer_state_t *state)
{
	if (state == NULL)
		return;

	state->last_x = 0;
	state->last_y = 0;
	state->last_contact_id = 0;
	state->buttons = 0;
	state->have_position = 0;
}

int
tp_pointer_feed(tp_pointer_state_t *state, const tp_pointer_sample_t *sample,
    tp_pointer_event_t *events, size_t event_capacity, size_t *event_count)
{
	tp_pointer_state_t next;
	tp_pointer_event_t pending[TP_POINTER_MAX_EVENTS];
	int64_t dx, dy;
	size_t n = 0;
	int error;

	if (event_count == NULL)
		return (EINVAL);
	*event_count = 0;

	if (state == NULL || sample == NULL ||
	    (sample->buttons & ~TP_POINTER_BUTTON_MASK) != 0 ||
	    (sample->contact_present != 0 && sample->contact_present != 1))
		return (EINVAL);

	/* Work on a private candidate so errors never half-update input state. */
	next = *state;

	if (sample->contact_present != 0) {
		if (next.have_position != 0 &&
		    next.last_contact_id == sample->contact_id) {
			dx = (int64_t)sample->x - (int64_t)next.last_x;
			dy = (int64_t)sample->y - (int64_t)next.last_y;
			if (dx < INT32_MIN || dx > INT32_MAX ||
			    dy < INT32_MIN || dy > INT32_MAX)
				return (EOVERFLOW);

			if (dx != 0) {
				error = add_event(pending, &n,
				    TP_POINTER_EVENT_REL_X, (int32_t)dx);
				if (error != 0)
					return (error);
			}
			if (dy != 0) {
				error = add_event(pending, &n,
				    TP_POINTER_EVENT_REL_Y, (int32_t)dy);
				if (error != 0)
					return (error);
			}
		}

		/*
		 * First point or identity change is baseline-only. In particular,
		 * never interpret the distance between two different contacts as
		 * pointer motion.
		 */
		next.last_x = sample->x;
		next.last_y = sample->y;
		next.last_contact_id = sample->contact_id;
		next.have_position = 1;
	} else {
		/* A lifted/lost contact invalidates the baseline for the next one. */
		next.have_position = 0;
		next.last_contact_id = 0;
	}

	if ((next.buttons & TP_POINTER_BUTTON_LEFT) !=
	    (sample->buttons & TP_POINTER_BUTTON_LEFT)) {
		error = add_event(pending, &n, TP_POINTER_EVENT_BUTTON_LEFT,
		    (sample->buttons & TP_POINTER_BUTTON_LEFT) != 0);
		if (error != 0)
			return (error);
	}
	if ((next.buttons & TP_POINTER_BUTTON_RIGHT) !=
	    (sample->buttons & TP_POINTER_BUTTON_RIGHT)) {
		error = add_event(pending, &n, TP_POINTER_EVENT_BUTTON_RIGHT,
		    (sample->buttons & TP_POINTER_BUTTON_RIGHT) != 0);
		if (error != 0)
			return (error);
	}
	next.buttons = sample->buttons;

	if (n > event_capacity || (n != 0 && events == NULL))
		return (ENOSPC);

	*state = next;
	for (size_t i = 0; i < n; i++)
		events[i] = pending[i];
	*event_count = n;
	return (0);
}

int
tp_pointer_reset(tp_pointer_state_t *state, tp_pointer_event_t *events,
    size_t event_capacity, size_t *event_count)
{
	tp_pointer_event_t pending[TP_POINTER_RESET_MAX_EVENTS];
	size_t n = 0;

	if (event_count == NULL)
		return (EINVAL);
	*event_count = 0;
	if (state == NULL)
		return (EINVAL);

	if ((state->buttons & TP_POINTER_BUTTON_LEFT) != 0) {
		pending[n].type = TP_POINTER_EVENT_BUTTON_LEFT;
		pending[n].value = 0;
		n++;
	}
	if ((state->buttons & TP_POINTER_BUTTON_RIGHT) != 0) {
		pending[n].type = TP_POINTER_EVENT_BUTTON_RIGHT;
		pending[n].value = 0;
		n++;
	}

	if (n > event_capacity || (n != 0 && events == NULL))
		return (ENOSPC);

	tp_pointer_init(state);
	for (size_t i = 0; i < n; i++)
		events[i] = pending[i];
	*event_count = n;
	return (0);
}
