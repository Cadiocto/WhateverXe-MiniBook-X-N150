/* SPDX-License-Identifier: MIT */
#include "bo.h"
#include <string.h>
enum { FRESH, BASELINE, CONTROL_SEEN, COMPARED, UNKNOWN };

/* f65a9df3, gen8_ppgtt.c gen8_init_scratch and gen8_ppgtt_create,
 * intel_gtt.c setup_scratch_page, i915_pci.c TGL_CACHELEVEL.
 * ADL-N SMEM, PAT 3 for uncached, no read-only support on graphics 12.
 * Narrow profile requires private scratch with contiguous CPU and DMA
 * extents. CPU alignment of 4K suffices even for aligned 64K DMA. */
static int
overlap(uint64_t a,unsigned na,uint64_t b,unsigned nb)
{
    return a<b+nb && b<a+na;
}

static int
path_ok(const struct bo_path *p)
{
    const struct proof_page *v[9];
    const uint64_t max_dma=UINT64_C(1)<<39;
    if (!p || p->has_scratch>1 || !p->epoch || !p->domain || !p->object ||
        !p->context || !p->seqno || p->word<16 || p->word>=1008 ||
        p->pat>3 || !p->va || (p->va&4095) || p->va>=(UINT64_C(1)<<47) ||
        p->root_dma!=p->pages[0].dma ||
        p->limit<(UINT64_C(1)<<32) || p->limit>(UINT64_C(1)<<52) ||
        (p->limit&(p->limit-1)) || !p->protected_pa ||
        p->protected_pa>=p->protected_end || p->protected_end>p->limit)
        return 0;
    for (unsigned i=0;i<9;i++) {
        const struct proof_page *a=i<5?p->pages+i:p->scratch+(i-5);
        v[i]=a;
        if (i>=5 && !p->has_scratch) {
            if (a->dma || a->cpu || a->length || a->epoch || a->domain)
                return 0;
            continue;
        }
        if ((a->length!=4096 && !(i==5 && a->length==65536)) ||
            a->domain!=p->domain || a->epoch!=p->epoch ||
            !a->dma || !a->cpu || (a->cpu&4095) || (a->dma&(a->length-1)) ||
            a->dma>max_dma-a->length || a->cpu>p->limit-a->length ||
            (a->cpu<p->protected_end && a->cpu+a->length>p->protected_pa))
            return 0;
        for (unsigned j=0;j<i;j++)
            if (overlap(a->cpu,a->length,v[j]->cpu,v[j]->length) ||
                overlap(a->dma,a->length,v[j]->dma,v[j]->length)) return 0;
    }
    return 1;
}

static int
snapshot_ok(const struct bo_path *p,const struct bo_snapshot *s)
{
    if (!s) return 0;
    for (unsigned i=0;i<4;i++) {
        unsigned index=(p->va>>(39-9*i))&511;
        uint64_t expected=p->pages[i+1].dma|3;
        uint64_t filler=p->has_scratch?(p->scratch[3-i].dma|27):0;
        if (i==3) expected|=(uint64_t)p->pat<<3;
        for (unsigned j=0;j<512;j++) {
            if (s->table[i][j]!=(index==j?expected:filler)) return 0;
            /* Each scratch table is entirely filled with its child. */
            if (i && p->has_scratch && s->filler[3-i][j]!=filler) return 0;
        }
    }
    /* poison_scratch_page selects zero in the non-debug profile. */
    for (unsigned i=0;i<p->scratch[0].length;i++)
        if (s->bytes[i]) return 0;
    return 1;
}

static int
bound(const struct bo_path *p,const struct bo_observation *o)
{
    return o && !o->access_error && o->object==p->object &&
        o->context==p->context && o->seqno==p->seqno &&
        o->domain==p->domain && o->epoch==p->epoch && snapshot_ok(p,o->image);
}

int
bo_open(struct bo_check *c,const struct bo_path *p,
    const struct bo_observation *o,uint64_t deadline)
{
    if (!c || c->state!=FRESH || c->self || !path_ok(p) || !bound(p,o) ||
        !o->cpu_sync_generation || o->time_ns>=deadline ||
        o->interrupt_counter==UINT64_MAX || o->fence_status ||
        o->completed_irq_seqno>=p->seqno || p->expected==o->page[p->word])
        return -1;
    c->path=*p;
    c->before=*o;
    c->before.image=NULL;
    c->deadline=deadline;
    c->self=c;
    c->state=BASELINE;
    return 0;
}

int
bo_observe(struct bo_check *c,enum bo_event ev,const struct bo_observation *o)
{
    if (!c || c->self!=c || (c->state!=BASELINE && c->state!=CONTROL_SEEN))
        return -1;
    const struct bo_path *p=&c->path;
    struct bo_observation *b=&c->before;
    unsigned state=c->state;
    c->state=UNKNOWN; /* loss, wrong order, timeout or extra writes are terminal */
    if (!bound(p,o) || o->time_ns<=b->time_ns || o->time_ns>c->deadline ||
        o->cpu_sync_generation<=b->cpu_sync_generation)
        return -1;
    if (state==BASELINE) {
        if (ev!=CONTROL || o->fence_status ||
            o->interrupt_counter!=b->interrupt_counter ||
            o->completed_irq_seqno!=b->completed_irq_seqno ||
            memcmp(o->page,b->page,sizeof(b->page))) return -1;
        *b=*o;
        b->image=NULL;
        c->state=CONTROL_SEEN;
        return 0;
    }
    if (ev!=RESULT || o->fence_status!=1 ||
        o->interrupt_counter!=b->interrupt_counter+1 ||
        o->completed_irq_seqno!=p->seqno) return -1;
    for (unsigned i=0;i<1024;i++)
        if (o->page[i]!=(i==p->word?p->expected:b->page[i])) return -1;
    c->state=COMPARED;
    return 0;
}

int
bo_retained(const struct bo_check *c)
{
    /* A successful data comparison is not proof of DMA drain. */
    return c && c->self==c && c->state!=FRESH;
}
