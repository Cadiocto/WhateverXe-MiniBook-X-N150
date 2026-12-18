#include "candidate.h"

/* Closed interval arithmetic. Space tags must agree before intersection. */
static bool valid(struct span a, enum space type, uint64_t top, uint64_t align)
{
    return a.kind == type && a.start != 0 && a.bytes != 0 &&
        a.start <= top && a.bytes - 1 <= top - a.start &&
        (a.start % align) == 0 && (a.bytes % align) == 0;
}

static bool overlaps(struct span a, struct span b)
{
    return a.start <= b.start ? b.start - a.start < a.bytes :
        a.start - b.start < b.bytes;
}

enum result classify(const struct identity *p)
{
    if (!p || p->vendor != 0x8086 || p->device != 0x46d4 ||
        p->subvendor != 0x1e50 || p->subdevice != 0x8039 ||
        p->class_code != 0x030000)
        return BAD_ID;
    if (p->revision != 0)
        return BAD_STEP;
    if (p->segment || p->bus || p->slot != 2 || p->function)
        return BAD_BDF;
    if (!p->mem64_0 || !p->mem64_2 || p->prefetch_0 || !p->prefetch_2 ||
        !valid(p->mmio, PA, PA_TOP, 16*MIB) || p->mmio.bytes != 16*MIB ||
        !valid(p->aperture, PA, PA_TOP, 256*MIB) || p->aperture.bytes != 256*MIB ||
        !valid(p->io, IO_PORT, 65535, 64) || p->io.bytes != 64 ||
        overlaps(p->mmio, p->aperture))
        return BAD_BAR;
    /* ADL-P / N, GT and media 12 A0, display 13 D0. Never attach. */
    return MATCH_OFFLINE;
}

enum result stolen(const struct identity *p, const struct memory *m, struct span *out)
{
    enum result rc = classify(p);
    if (!out)
        return NO_PROOF;
    *out = (struct span){UNKNOWN,0,0};
    if (rc != MATCH_OFFLINE)
        return rc;
    if (!m || !m->stable_config || !m->complete_map ||
        !m->translation_known || !m->fb_pinned || m->count > 8)
        return NO_PROOF;
    if (m->ggc > 0xffff || m->low == UINT32_MAX || m->high == UINT32_MAX)
        return BAD_ADDRESS;
    uint32_t gms = m->ggc >> 8;
    /* 0xff is outside the documented 0xf0..0xfe interval. Fail closed. */
    if (!gms || gms == 0xff)
        return BAD_GMS;
    struct span s = { PA, ((uint64_t)m->high << 32) | (m->low & UINT32_C(0xfff00000)),
        gms < 0xf0 ? gms * (32*MIB) : (gms - 0xef) * (4*MIB) };
    if (!valid(s, PA, PA_TOP, MIB))
        return BAD_ADDRESS;
    /* Positive tests use an independently proved exact reservation. */
    if (!valid(m->ownership, PA, PA_TOP, MIB) ||
        s.start != m->ownership.start || s.bytes != m->ownership.bytes ||
        !valid(m->rmrr, PA, PA_TOP, PAGE_BYTES) || m->rmrr.bytes != 68*MIB ||
        !valid(m->scanout, PA, PA_TOP, 1) || m->scanout.bytes < SCAN_BYTES)
        return BAD_RESERVE;
    if (overlaps(s,p->mmio) || overlaps(s,p->aperture) ||
        overlaps(m->rmrr,p->mmio) || overlaps(m->rmrr,p->aperture) ||
        overlaps(m->scanout,p->mmio) || overlaps(m->scanout,p->aperture))
        return BAR_CONFLICT;
    if (overlaps(s,m->rmrr))
        return RMRR_CONFLICT;
    if (overlaps(s,m->scanout))
        return FB_CONFLICT;
    for (size_t i = 0; i < m->count; i++) {
        if (!valid(m->excluded[i], PA, PA_TOP, 1))
            return BAD_RESERVE;
        if (overlaps(s,m->excluded[i]))
            return RESERVED_CONFLICT;
    }
    *out = s;
    return MATCH_OFFLINE;
}

/* Model a single DDI mapping. Refuse ambiguous aliases and bounced DMA. */
enum result check_binding(const struct binding *b)
{
    if (!b || !b->pinned || b->in_flight || !b->coherent_or_synced)
        return NO_PROOF;
    if (!b->domain || b->domain != b->device_domain || !b->generation ||
        b->generation != b->bound_generation)
        return BAD_DOMAIN;
    /* Refuse the copy-buffer edge in rootnex_get_sgl: addr+size > hi. */
    if (!valid(b->page, PA, PA_TOP, PAGE_BYTES) || b->page.bytes > PA_TOP-b->page.start)
        return BAD_ADDRESS;
    if (!b->cookie_valid || b->bounced ||
        !valid(b->cookie, IOVA, DMA_TOP, PAGE_BYTES) || b->cookie.bytes != b->page.bytes)
        return BAD_COOKIE;
    if (b->cpu.start < UINT64_C(0xffff800000000000))
        return BAD_VA;
    if (!valid(b->cpu, CPU_VA, UINT64_MAX, PAGE_BYTES) ||
        !valid(b->gpu, GPU_VA, GPU_TOP, PAGE_BYTES) ||
        b->gpu.bytes != b->page.bytes || b->cpu.bytes != b->page.bytes)
        return BAD_VA;
    return MATCH_OFFLINE;
}

/* Output is an offset in a model, never a pointer. */
bool rotate(uint32_t x, uint32_t y, unsigned turns, uint32_t pitch, uint64_t *at)
{
    if (!at || x >= 1920 || y >= 1200 || turns != 1 || pitch != 4800)
        return false;
    *at = (uint64_t)pitch*x + 4*(1199-y);
    return *at <= SCAN_BYTES-4;
}
