/*
 * CHUWI MiniBook X N150 — illumos VUID/Firm_event event translation.
 *
 * This maps normalized pointer events onto the existing illumos workstation
 * VUID namespace. It intentionally does not invent a multitouch ABI: the
 * standard Firm_event stream represents pointer motion and buttons, not
 * five independent MT slots.
 */
#ifndef TP_VUID_MAP_H
#define TP_VUID_MAP_H

#include <sys/vuid_event.h>
#ifdef _KERNEL
#include <sys/stdint.h>
#else
#include <stdint.h>
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef enum tp_vuid_event_kind {
    TP_VUID_REL_X = 1,
    TP_VUID_REL_Y,
    TP_VUID_BUTTON_LEFT,
    TP_VUID_BUTTON_RIGHT
} tp_vuid_event_kind_t;

/* Fill a Firm_event. Timestamp is left zero for the STREAMS publisher to set. */
int tp_vuid_map_event(tp_vuid_event_kind_t kind, int32_t value,
    Firm_event *event);

#ifdef __cplusplus
}
#endif
#endif /* TP_VUID_MAP_H */
