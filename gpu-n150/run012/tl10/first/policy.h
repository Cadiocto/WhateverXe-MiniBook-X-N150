// SPDX-License-Identifier: MIT
#ifndef TL10_POLICY_H
#define TL10_POLICY_H
#include "first.h"
#include <string.h>

enum { FIRST_PAGE = 1024, FIRST_SIZE = 3 * FIRST_PAGE,
       FIRST_TARGET = FIRST_PAGE + 511, FIRST_NS = 100000000 };
_Static_assert(FIRST_SIZE * sizeof(uint32_t) == 12288, "unexpected size");

static inline uint32_t
seed_word(const struct first_id *n, unsigned j)
{
    /* All 128 trial bits in every group of four adjacent words. */
    return n->word[j & 3] ^ UINT32_C(0xc93f7801) ^ (j * UINT32_C(0x3c6ef35f));
}

static inline unsigned
mismatches(const struct first_id *n, const uint32_t *p)
{
    unsigned bad = 0;
    for (unsigned j = 0; j < FIRST_SIZE; j++) {
        uint32_t want = seed_word(n, j);
        if (j == FIRST_TARGET)
            want ^= UINT32_C(0x9e3779b9);
        bad += p[j] != want;
    }
    return bad;
}

static inline bool
valid_id(const struct first_id *n)
{
    return n->word[0] || n->word[1] || n->word[2] || n->word[3];
}

static inline bool
valid_ticket(const struct first_ticket *t, const struct first_id *n)
{
    return valid_id(n) && !memcmp(t->id.word, n->word, sizeof n->word) &&
        t->owner && t->generation && t->context && t->domain && t->console &&
        t->device && !t->segment && t->bdf == 0x10 && t->vendor == 0x8086 &&
        t->product == 0x46d4 && t->subvendor == 0x1e50 &&
        t->subproduct == 0x8039 && !t->revision && t->exclusive && t->pinned &&
        t->authorized && t->image_ok;
}

static inline bool
same_session(const struct first_ticket *a, const struct first_ticket *b)
{
    return valid_ticket(a,&a->id) && valid_ticket(b,&a->id) &&
        a->owner == b->owner && a->generation == b->generation &&
        a->context == b->context && a->device == b->device &&
        a->domain == b->domain && a->console == b->console;
}

static inline bool
valid_binding(const struct first_ticket *t, unsigned b,
    const struct first_binding *a)
{
    return same_session(t,&a->ticket) && a->gem && a->arm && b &&
        a->name == b && a->bytes == 12288 && a->offset == 4096 &&
        a->range == 4096;
}

static inline bool
valid_engine(const struct first_binding *a, const struct first_submission *j,
    const struct first_engine *e)
{
    return valid_binding(&a->ticket,a->name,a) &&
        valid_binding(&a->ticket,a->name,&j->binding) &&
        j->binding.arm == a->arm && j->binding.gem == a->gem &&
        valid_binding(&a->ticket,a->name,&e->binding) &&
        e->binding.arm == a->arm && e->binding.gem == a->gem &&
        j->timeline && e->timeline == j->timeline &&
        j->fence && e->fence == j->fence && j->seqno && e->retired == j->seqno &&
        e->engine_class == 0 && e->instance == 0 && e->dispatches == 1 &&
        e->iris && e->hw_completion && e->shader_verified &&
        e->target_written && !e->reset && !e->fault;
}

static inline bool
valid_stop(const struct first_ticket *t, const struct first_stop *s)
{
    return same_session(t,&s->ticket) &&
        s->idle_generation == t->generation &&
        s->drain_generation == t->generation &&
        s->gt_guc_idle && s->independent_drain &&
        s->cpu_revoked && s->safe_to_release;
}

static inline bool
on_time(uint64_t start, uint64_t end)
{
    return end >= start && end - start < FIRST_NS;
}
#endif
