/*
 * Portable relative-pointer state machine for the CHUWI touchpad driver.
 *
 * The caller must decode and validate the device-specific HID report before
 * passing a normalized single-contact sample here. Coordinates are contact
 * surface coordinates, never display coordinates.
 */
#ifndef TP_POINTER_CORE_H
#define TP_POINTER_CORE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define TP_POINTER_BUTTON_LEFT  UINT8_C(0x01)
#define TP_POINTER_BUTTON_RIGHT UINT8_C(0x02)
#define TP_POINTER_BUTTON_MASK \
    (TP_POINTER_BUTTON_LEFT | TP_POINTER_BUTTON_RIGHT)

#define TP_POINTER_MAX_EVENTS 4U
#define TP_POINTER_RESET_MAX_EVENTS 2U

typedef enum tp_pointer_event_type {
	TP_POINTER_EVENT_REL_X = 1,
	TP_POINTER_EVENT_REL_Y = 2,
	TP_POINTER_EVENT_BUTTON_LEFT = 3,
	TP_POINTER_EVENT_BUTTON_RIGHT = 4
} tp_pointer_event_type_t;

typedef struct tp_pointer_event {
	tp_pointer_event_type_t type;
	/* Relative delta for REL_X/REL_Y; 1=pressed, 0=released for buttons. */
	int32_t value;
} tp_pointer_event_t;

typedef struct tp_pointer_sample {
	/* A caller-selected primary finger/contact is currently in range. */
	uint8_t contact_present;
	/* Absolute coordinates on the touch surface, decoded from the HID report. */
	int32_t x;
	int32_t y;
	/* Normalized physical button state; mapping comes from the real report. */
	uint8_t buttons;
} tp_pointer_sample_t;

typedef struct tp_pointer_state {
	int32_t last_x;
	int32_t last_y;
	uint8_t buttons;
	uint8_t have_position;
} tp_pointer_state_t;

void tp_pointer_init(tp_pointer_state_t *state);

/*
 * Convert one normalized report into zero or more relative/button events.
 *
 * On EINVAL, EOVERFLOW or ENOSPC, state is left unchanged and *event_count is
 * zero. The first sample of every contact only establishes a baseline. No
 * absolute-coordinate event exists in this interface.
 */
int tp_pointer_feed(tp_pointer_state_t *state,
    const tp_pointer_sample_t *sample, tp_pointer_event_t *events,
    size_t event_capacity, size_t *event_count);

/* Synthesize button releases and clear contact tracking during teardown. */
int tp_pointer_reset(tp_pointer_state_t *state, tp_pointer_event_t *events,
    size_t event_capacity, size_t *event_count);

#ifdef __cplusplus
}
#endif

#endif /* TP_POINTER_CORE_H */
