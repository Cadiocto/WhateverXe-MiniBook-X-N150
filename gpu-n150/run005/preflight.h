/* RUN005 isolated experiment. Inputs are already decoded values, never PCI handles. */
#ifndef RUN005_PREFLIGHT_H
#define RUN005_PREFLIGHT_H
enum n150_owner { N150_UNKNOWN, N150_FIRMWARE, N150_CONSOLE, N150_RELEASED };
enum n150_action { N150_REFUSE, N150_DESCRIBE, N150_LEGACY };
struct n150_snapshot {
    unsigned vendor, device, subvendor, subdevice, revision, class_code;
    unsigned segment, bus, slot, function;
    unsigned version, complete, stable, resources_ok, owner;
    unsigned long long epoch, current_epoch;
};

static enum n150_action
n150_decide(const struct n150_snapshot *s, unsigned inventory)
{
    static const unsigned short legacy[] = {
#include "legacy.inc"
    };
    unsigned i;
    if (!s || s->version != 1 || s->complete != 1 || s->stable != 1 ||
        s->resources_ok != 1 || !s->epoch || s->epoch != s->current_epoch ||
        s->vendor != 0x8086 || s->device > 0xffff || s->revision > 0xff ||
        s->subvendor > 0xffff || s->subdevice > 0xffff || s->class_code != 0x030000 ||
        s->segment > 0xffff || s->bus > 255 || s->slot > 31 || s->function > 7 ||
        s->owner < N150_FIRMWARE || s->owner > N150_RELEASED)
        return N150_REFUSE;
    if (s->device == 0x46d4) {
        if (inventory == 1 && s->subvendor == 0x1e50 && s->subdevice == 0x8039 &&
            !s->revision && !s->segment && !s->bus && s->slot == 2 && !s->function)
            return N150_DESCRIBE;
        return N150_REFUSE;
    }
    if (inventory || s->owner != N150_RELEASED)
        return N150_REFUSE;
    for (i = 0; i < sizeof (legacy) / sizeof (legacy[0]); ++i)
        if (s->device == legacy[i])
            return N150_LEGACY;
    return N150_REFUSE;
}
#endif
