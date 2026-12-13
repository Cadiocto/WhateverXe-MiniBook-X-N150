#include "tp_vuid_map.h"

#ifdef _KERNEL
#include <sys/systm.h>
#else
#include <string.h>
#endif

int
tp_vuid_map_event(tp_vuid_event_kind_t kind, int32_t value, Firm_event *event)
{
    if (event == NULL)
        return (-1);
    (void)memset(event, 0, sizeof (*event));

    switch (kind) {
    case TP_VUID_REL_X:
        event->id = (ushort_t)(vuid_id_addr(VKEY_FIRST) |
            vuid_id_offset(LOC_X_DELTA));
        event->pair_type = FE_PAIR_ABSOLUTE;
        event->pair = (uchar_t)vuid_id_offset(LOC_X_ABSOLUTE);
        event->value = value;
        return (0);
    case TP_VUID_REL_Y:
        event->id = (ushort_t)(vuid_id_addr(VKEY_FIRST) |
            vuid_id_offset(LOC_Y_DELTA));
        event->pair_type = FE_PAIR_ABSOLUTE;
        event->pair = (uchar_t)vuid_id_offset(LOC_Y_ABSOLUTE);
        event->value = value;
        return (0);
    case TP_VUID_BUTTON_LEFT:
        if (value != 0 && value != 1)
            return (-1);
        event->id = (ushort_t)(vuid_id_addr(VKEY_FIRST) |
            vuid_id_offset(BUT(1)));
        event->pair_type = FE_PAIR_NONE;
        event->value = value ? VKEY_DOWN : VKEY_UP;
        return (0);
    case TP_VUID_BUTTON_RIGHT:
        if (value != 0 && value != 1)
            return (-1);
        event->id = (ushort_t)(vuid_id_addr(VKEY_FIRST) |
            vuid_id_offset(BUT(3)));
        event->pair_type = FE_PAIR_NONE;
        event->value = value ? VKEY_DOWN : VKEY_UP;
        return (0);
    default:
        return (-1);
    }
}
