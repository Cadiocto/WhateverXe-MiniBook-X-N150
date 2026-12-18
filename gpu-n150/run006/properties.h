/* Standalone RUN006 model. No devinfo, registers or kernel entry points. */
#include <stdint.h>
#include "preflight.h"

enum field {
    VENDOR, DEVICE, SUBVENDOR, SUBDEVICE, REVISION, CLASS_CODE,
    SEGMENT, BUS, SLOT, FUNCTION, OWNER, RESOURCES, NFIELDS
};
enum origin { CONFIG = 1, HANDOVER, ALLOCATOR };
struct property {
    unsigned id, origin, bytes, present;
    uint64_t value, generation, node;
};
struct batch {
    unsigned version, count;
    uint64_t node, begin, end;
    struct property fields[NFIELDS];
};
/* Supplied independently by the harness. Never reconstructed from batch flags. */
struct receipt {
    uint64_t node, generation;
    unsigned expected[NFIELDS], held;
};

static unsigned
source_for(unsigned i)
{
    return i == OWNER ? HANDOVER : i == RESOURCES ? ALLOCATOR : CONFIG;
}

/* Model typed scalar values, not the byte order or wire format of DDI props. */
static int
decode(const struct batch *b, const struct receipt *r, struct n150_snapshot *out)
{
    static const unsigned limit[] = {65535,65535,65535,65535,255,0xffffff,
        65535,255,31,7,N150_RELEASED,1};
    unsigned vals[NFIELDS] = {0}, seen[NFIELDS] = {0};
    if (!out)
        return 0;
    *out = (struct n150_snapshot){0};
    if (!b || !r || b->version != 1 || b->count != NFIELDS || !b->begin ||
        b->begin != b->end || b->end != r->generation || r->held != 1 ||
        !b->node || b->node != r->node || b->end == UINT64_MAX)
        return 0;
    for (unsigned j = 0; j < NFIELDS; ++j) {
        const struct property *p = &b->fields[j];
        unsigned i = p->id;
        if (i >= NFIELDS || seen[i] || p->present != 1 ||
            p->node != r->node || p->generation != r->generation ||
            p->origin != source_for(i) || p->bytes != sizeof(uint32_t) ||
            p->value > limit[i] || p->value != r->expected[i])
            return 0;
        seen[i] = 1;
        vals[i] = (unsigned)p->value;
    }
    if (!vals[RESOURCES] || !vals[OWNER])
        return 0;
    *out = (struct n150_snapshot){
        vals[VENDOR], vals[DEVICE], vals[SUBVENDOR], vals[SUBDEVICE],
        vals[REVISION], vals[CLASS_CODE], vals[SEGMENT], vals[BUS], vals[SLOT],
        vals[FUNCTION], 1,1,1,vals[RESOURCES],vals[OWNER],b->end,r->generation
    };
    return 1;
}
