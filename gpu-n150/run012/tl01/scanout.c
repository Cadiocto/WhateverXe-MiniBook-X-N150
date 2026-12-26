/* SPDX-License-Identifier: MIT */
#include "scanout.h"

/* intel_gtt.h GEN12_GGTT_PTE_ADDR_MASK and gen8_ggtt_pte_decode.
 * Narrow profile: ordinary present system pages, no local or extra bits. */
#define GGTT_ADDRESS ((UINT64_C(1)<<46)-4096)
#define DMA_LIMIT (UINT64_C(1)<<39)
enum { EMPTY, BUSY, PREPARED, VERIFIED, COMPARED, REFUSED };
struct walk {
    struct scan_plan *s;
    int (*read)(void *, uint64_t, uint64_t *);
};

static int
valid(const struct scan_plan *s)
{
    return s->in.valid(s->in.cookie,s->in.domain,s->in.epoch)==0;
}

static int
page(void *ctx,uint64_t offset,struct adln_fb_pte *out)
{
    struct walk *w=ctx;
    struct scan_plan *s=w->s;
    uint64_t raw=0, pa=UINT64_MAX, dma;
    if (!valid(s) || w->read(s->in.cookie,offset,&raw) || !valid(s) ||
        (raw & ~GGTT_ADDRESS)!=1)
        return ADLN_FB_EPTE_READ;
    dma=raw & GGTT_ADDRESS;
    if (dma>=DMA_LIMIT ||
        s->in.resolve(s->in.cookie,s->in.domain,s->in.epoch,dma,&pa) ||
        !valid(s) || (pa & 4095) || pa>=s->plan.cpu_pa_limit_exclusive)
        return ADLN_FB_EPTE_READ;
    *out=(struct adln_fb_pte){pa,ADLN_FB_PTE_PRESENT,0};
    return 0;
}

int
scan_prepare(struct scan_plan *s,const struct scan_input *in)
{
    struct adln_pci_resource_inventory bars;
    struct adln_stolen_candidate c;
    struct adln_range aperture, expected, second;
    const struct adln_pci_resource_record *bar;
    uint64_t size,limit;
    int err;
    if (!s || s->state!=EMPTY || s->self || !in || !in->valid ||
        !in->resolve || !in->epoch || !in->domain || in->primary!=1 ||
        in->subsystem_vendor!=0x1e50 || in->subsystem_device!=0x8039 ||
        in->revision || in->width!=1200 || in->height!=1920 ||
        in->pitch!=4800 || in->bpp!=32)
        return ADLN_EINVAL;
    if (adln_amd64_pa_limit(in->pa_bits,&in->highest_pfn,&limit) ||
        limit!=in->npe.limit || adln_oi_npe_resources(&in->npe,&bars))
        return ADLN_ERANGE;
    bar=&bars.records[bars.memory_rnumber[2]];
    size=(uint64_t)in->pitch*in->height;
    if (in->aperture_pa<bar->cpu_start || in->aperture_pa>bar->cpu_end_exclusive ||
        size>bar->cpu_end_exclusive-in->aperture_pa ||
        in->framebuffer_pa>=limit || size>limit-in->framebuffer_pa)
        return ADLN_ERANGE;
    aperture=(struct adln_range){in->aperture_pa,size,in->aperture_pa+size};
    expected=(struct adln_range){in->framebuffer_pa,size,in->framebuffer_pa+size};
    s->self=s;
    s->state=BUSY;
    s->in=*in;
    in=&s->in;
    if (!valid(s) || adln_stolen_decode(&in->saved_config,&c.stolen) ||
        adln_stolen_decode(&in->saved_config,&second) || !valid(s) ||
        c.stolen.start!=second.start || c.stolen.size!=second.size) {
        err=ADLN_EREAD;
        goto fail;
    }
    c.phys_addr_limit_exclusive=limit;
    c.resource_end_inclusive=c.stolen.end_exclusive-1;
    err=adln_amd64_fb_preflight(&c,&aperture,&expected,5,2,
        bars.memory_bars,bars.memory_count);
    if (err) goto fail;
    s->regnum[0]=bars.memory_rnumber[0];
    s->regnum[1]=bars.memory_rnumber[2];
    s->regnum[2]=bars.io_rnumber[4];
    if (bars.memory_count!=2) {
        err=ADLN_ERANGE;
        goto fail;
    }
    for (unsigned i=0;i<2;i++) s->bar[i]=bars.memory_bars[i].cpu;
    s->stolen=c.stolen;
    s->plan=(struct adln_fb_pte_plan){aperture.start-bar->cpu_start,
        bar->size,expected.start,size,limit,0};
    err=adln_fb_holds_acquire(&in->hold,in->cookie,&s->holds);
    if (err) goto fail;
    if (!valid(s)) {
        adln_fb_holds_release(&in->hold,in->cookie,&s->holds);
        err=ADLN_EREAD;
        goto fail;
    }
    s->state=PREPARED;
    return 0;
fail:
    *s=(struct scan_plan)SCAN_PLAN_INIT;
    return err;
}

int
scan_verify(struct scan_plan *s,int (*read)(void *,uint64_t,uint64_t *))
{
    struct walk w={s,read};
    int err;
    if (!s || s->self!=s || s->state!=PREPARED || !read ||
        s->holds.acquired_mask!=((1u<<ADLN_FB_HOLD_COUNT)-1))
        return ADLN_EINVAL;
    s->state=BUSY;
    err=adln_fb_pte_preflight(&s->plan,&s->stolen,page,&w,&s->physical);
    s->state=err?REFUSED:VERIFIED;
    return err; /* No retry. Caller explicitly drops read-only holds. */
}

int
scan_drop(struct scan_plan *s)
{
    int err;
    if (!s || s->self!=s || s->state==BUSY || s->state==EMPTY)
        return ADLN_EINVAL;
    s->state=BUSY;
    err=adln_fb_holds_release(&s->in.hold,s->in.cookie,&s->holds);
    if (!err) *s=(struct scan_plan)SCAN_PLAN_INIT;
    else s->state=REFUSED;
    return err;
}

/* bo_open has checked ranges, arithmetic and all nine mapping sizes.
 * Resolve every 4K in a 64K extent, including the last. A public address
 * lookup or a bare PCI DMA mask cannot serve as this snapshot resolver. */
static int
bindings(const struct scan_plan *s,const struct bo_path *p)
{
    for (unsigned i=0;i<9;i++) {
        const struct proof_page *a=i<5?p->pages+i:p->scratch+(i-5);
        for (unsigned b=0;b<2;b++)
            if (a->cpu<s->bar[b].end_exclusive &&
                a->cpu+a->length>s->bar[b].start) return 0;
        for (unsigned off=0;off<a->length;off+=4096) {
            uint64_t pa=UINT64_MAX;
            if (!valid(s) ||
                s->in.resolve(s->in.cookie,p->domain,p->epoch,a->dma+off,&pa) ||
                pa!=a->cpu+off || !valid(s)) return 0;
        }
    }
    return 1;
}

int
scan_check_bo(struct scan_plan *s,const struct bo_path *path,
    const struct bo_observation trace[3],uint64_t deadline)
{
    struct bo_check ck={0};
    int ok;
    if (!s || s->self!=s || s->state!=VERIFIED) return ADLN_EINVAL;
    s->state=BUSY;
    ok=path && trace && path->has_scratch==1 &&
        path->domain==s->in.domain && path->epoch==s->in.epoch &&
        path->limit==s->plan.cpu_pa_limit_exclusive &&
        path->protected_pa==s->stolen.start &&
        path->protected_end==s->stolen.end_exclusive &&
        s->holds.acquired_mask==((1u<<ADLN_FB_HOLD_COUNT)-1) && valid(s) &&
        !bo_open(&ck,path,&trace[0],deadline) && bindings(s,&ck.path) &&
        !bo_observe(&ck,CONTROL,&trace[1]) && bindings(s,&ck.path) &&
        !bo_observe(&ck,RESULT,&trace[2]) && bindings(s,&ck.path);
    s->state=ok?COMPARED:REFUSED;
    return ok?0:ADLN_EREAD;
}
