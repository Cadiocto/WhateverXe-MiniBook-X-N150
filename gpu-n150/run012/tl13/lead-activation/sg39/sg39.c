/* SPDX-License-Identifier: MIT
 * Exercise the production SG walker using only the TL11 host primitives.
 * Device addresses here are made up, GPU VAs and lengths are from account7.
 */
#include "mock.h"
#include "sg.inc"

static const struct {
    u64 va;
    u32 pages, grant;
} objects[] = {
#include "objects.inc"
};

enum { N = sizeof(objects)/sizeof(objects[0]) };
static struct i915n_sg_page snapshot[I915N_SG_LIMIT];
static struct drm_i915_private dev;
static struct drm_i915_gem_object gem[N];
static struct i915_vma_resource resources[N];
static struct i915_vma views[N];
static struct eb_vma ev[N];
static struct sg_table tables[N];
static struct i915_execbuffer eb = { .vma=ev, .i915=&dev, .i915n_pages=snapshot };

static bool capture(void)
{
    eb.i915n_npages = 0;
    bool ok = i915n_check3_sg(&eb, true);
    assert(eb.i915n_npages == (ok ? 725u : 0u));
    if (ok)
        assert(i915n_check3_sg(&eb, false));
    return ok;
}

int main(int argc, char **argv)
{
    const u64 limit = 1ULL << 39;
    struct i915n_check3 *c = &dev.i915n.check3;
    unsigned pos=0, high=0, tested=0, passed=0;
    assert(argc==2 && (!strcmp(argv[1],"before") || !strcmp(argv[1],"after")));
    bool before = !strcmp(argv[1],"before");
    c->count=N;
    for (u32 i=0; i<N; ++i) {
        const u32 n=objects[i].pages;
        const u64 size=(u64)n<<12;
        struct sg_table *st=&tables[i];
        fixture_sg(st,n,pos);
        pos+=n;
        if (objects[i].va>=limit)
            high+=n;
        if (objects[i].grant)
            for (u32 j=0; j<n; ++j)
                st->sgl[j].addr = 0x200000 + j*4096;
        c->objects[i] = &gem[i];
        gem[i].pins=1;
        gem[i].base.size=size;
        c->backing[i]=gem[i].mm.pages=resources[i].bi.pages=st;
        eb.i915n_res[i]=&resources[i];
        views[i]=(struct i915_vma){ .obj=&gem[i], .size=size, .pages=st,
            .resource=&resources[i], .pinned=true, .offset=objects[i].va };
        c->pinned[i].vma=ev[i].vma=&views[i];
        c->pinned[i].start=objects[i].va;
        c->pinned[i].size=size;
    }
    assert(pos==725 && high==549 && capture());
    for (u32 i=0; i<N; ++i) {
        if (objects[i].grant) continue;
        struct scatterlist *sg = &tables[i].sgl[objects[i].pages-1];
        const u64 dma=sg->addr, pa=sg->page->pa;
        sg->page->pa=(1ULL<<46)-4096;
        sg->addr=limit-4096;
        assert(capture());
        sg->addr=limit;
        assert(!i915n_check3_sg(&eb,false));
        for (u32 bit=39; bit<48; ++bit) {
            sg->addr=1ULL<<bit;
            bool ok=capture();
            assert(ok==before);
            passed+=ok;
            ++tested;
        }
        sg->addr=1ULL<<48;
        assert(!capture());
        sg->addr=limit-1;
        assert(!capture());
        sg->addr=dma;
        sg->page->pa=1ULL<<46;
        assert(!capture());
        sg->page->pa=pa;
        assert(capture());
    }
    assert(tested==72 && passed==(before?72u:0u));
    printf("%s: 9 BO, 725 SG pages, %u pages at GPU VA >= 2^39. "
        "Accepted out-of-range IOVAs: %u/%u. Last legal page and high PA accepted.\n",
        argv[1], high, passed, tested);
    return 0;
}
