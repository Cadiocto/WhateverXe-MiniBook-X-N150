/* Host substitutes for kmem, the DVMA arena and DMA-consistent backing.
 * Construction and encoding of the tables use the pinned Gate routines. */
static pgtable_t pool[6], *next_pages[6][512];
static hw_pdte_t mem[6][512] __attribute__((aligned(4096)));
static unsigned used, freed, range, returned, limit;
static uint32_t words[3072];
static int reserved,oom;
static void setup(void)
{
    mode=0;
    __builtin_memset(second_level,0,sizeof second_level);
    __builtin_memset(links,0,sizeof links);
    CHECK(!attempt(0) && seen==1 && published(rec->nr_grant,rec->nr_gen));
    dom.dom_dvma_arena=(void *)&pool;
    unit.immu_pgtable_cache=(void *)&mem;
    CHECK(!advance(0,rec->nr_gen));
    limit=6;
    used=freed=range=returned=reserved=oom=0;
    for (unsigned i=0;i<3072;i++) words[i]=(uint32_t)rec->nr_gen ^ (i*7919U);
}
void *kmem_cache_alloc(kmem_cache_t *c,int flags)
{
    CHECK(c==unit.immu_pgtable_cache && used<6 && !locks && !rw);
    if (used==limit) return 0;
    unsigned n=used++;
    pool[n]=(pgtable_t){.hwpg_paddr=0x300000+n*4096,.hwpg_vaddr=(void*)mem[n],
        .swpg_next_array=next_pages[n]};
    __builtin_memset(mem[n],0x41,4096);
    return &pool[n];
}
void kmem_cache_free(kmem_cache_t *c,void *v)
{
    unsigned n=((pgtable_t*)v)-pool;
    CHECK(c==unit.immu_pgtable_cache && !locks && !rw && n<used && !(freed & (1U<<n)));
    for(unsigned i=0;i<512;i++) CHECK(!mem[n][i] && !next_pages[n][i]);
    freed|=1U<<n;
}
void *vmem_xalloc(vmem_t *a,size_t n,size_t al,size_t ph,size_t nc,void *lo,void *hi,int flags)
{
    CHECK(a==dom.dom_dvma_arena && !range && !locks && !rw && n==12288 && al==0x200000);
    if (reserved) return 0;
    range=1;
    return (void*)0x40200000;
}
void vmem_free(vmem_t *a,void *v,size_t n)
{
    CHECK(a==dom.dom_dvma_arena && range && !returned && v==(void*)0x40200000 && n==12288 && !locks && !rw);
    returned++;
}
