/* Host backend only. No direct writes to the lease, domain registry,
 * active endpoints, QI command descriptors or driver receipts. */
extern void history(dev_info_t *, int);
extern int lkpi_npe_accept(dev_info_t *,void *);
extern void *fixture(dev_info_t *,int);
extern int published(const void *,uint64_t);
extern int advance(unsigned,uint64_t);
static iommulib_unit_t iu;
static immu_isolation_t cold;
static immu_payload_t payload;
static uint64_t ptes[2250], metadata[8], top[512] __attribute__((aligned(4096)));
static pgtable_t *links[512], pool[6], *next_pages[6][512];
static hw_pdte_t mem[6][512] __attribute__((aligned(4096)));
static npe_panel_t panel;
static int scenario, frames, used, held, arena, initialized, did, maps, disposals;
static int serial[3], retired, range, returned;
static uint32_t words[3072];
static npe_audit_t *audit = &dev.devi_npe_audit;
static npe_retire_t *rec = &dev.devi_npe_audit.na_retire;

void list_insert_head(list_t *l, void *p)
{
    CHECK(locks && p == &cold.domain);
    if(l == &unit.immu_domain_list) {
        CHECK(!listed && rw == 1);
        listed = p;
    } else {
        CHECK(l == &immu_xlate_domain_list && !rw && listed == p);
    }
}
static void bdf_domain_insert(immu_devi_t *p, domain_t *d)
{
    CHECK(!locks && !rw && p == &id && d == listed && !hashed);
    if (scenario != 40) hashed = d;
    if (scenario == 51) audit->na_revoked = 1;
}
void rw_init(krwlock_t *l, char *n, krw_type_t flags, void *arg)
{
    CHECK(l == &cold.domain.dom_pgtable_rwlock && !initialized);
    ++initialized;
}
void rw_destroy(krwlock_t *l)
{
    CHECK(l == &cold.domain.dom_pgtable_rwlock && initialized == 1);
    --initialized;
}
void *kmem_zalloc(size_t n,int flags)
{
    CHECK(!locks && !rw);
    if (n == sizeof cold) {
        if (held || scenario == 1) return 0;
        ++held;
        __builtin_memset(&cold, 0, sizeof cold);
        return &cold;
    }
    CHECK(n == sizeof payload && held && !maps);
    __builtin_memset(&payload, 0, sizeof payload);
    ++maps;
    return &payload;
}
void kmem_free(void *p,size_t n)
{
    CHECK(!locks && !rw);
    if (p == &cold) {
        CHECK(held && n == sizeof cold && !listed);
        --held;
    } else {
        CHECK(p == &payload && maps && n == sizeof payload);
        --maps;
    }
}
void *kmem_cache_alloc(kmem_cache_t *c,int flags)
{
    CHECK(c == unit.immu_pgtable_cache && !locks && !rw);
    if (!used) {
        if (scenario == 4) return 0;
        ++used;
        return &asr;
    }
    int n = used++ - 1;
    CHECK(n >= 0 && n < 6);
    pool[n]=(pgtable_t){.hwpg_paddr=0x300000+n*4096,.hwpg_vaddr=(void*)mem[n],
        .swpg_next_array=next_pages[n]};
    if (n == 3 && scenario >= 60 && scenario < 68) {
        const uint64_t badpa[] = {0x4000, 0x3000, 0x5000, 0x1000,
            0x2000, 0x1ff000, 0x80100000, 0x40000000};
        pool[n].hwpg_paddr = badpa[scenario - 60];
    }
    __builtin_memset(mem[n],0x41,4096);
    return &pool[n];
}
void kmem_cache_free(kmem_cache_t *c, void *p)
{
    CHECK(c == unit.immu_pgtable_cache && used && !locks && !rw);
    if (p == &asr) {
        CHECK(!listed && used == 1);
        --used;
        return;
    }
    unsigned n = (pgtable_t*)p - pool;
    CHECK(n < 6 && !(disposals & (1U<<n)));
    for(unsigned i=0;i<512;i++) CHECK(!mem[n][i] && !next_pages[n][i]);
    disposals |= 1U << n;
}
void *vmem_alloc(vmem_t *a, size_t n, int flags)
{
    CHECK(!locks && !rw && a == unit.immu_did_arena && n == 1 && !did);
    if (scenario == 2) return 0;
    ++did;
    return (void*)7;
}
vmem_t *vmem_create(const char *n,void *base,size_t len,size_t align,
    vmem_alloc_t *alloc, vmem_free_t *free_func, vmem_t *src,size_t cache,int flags)
{
    CHECK(!locks && !rw && !arena && base == (void*)0x200000 && align == 4096 &&
        len == 12288 && !src && !cache && !alloc && !free_func);
    if (scenario == 3) return 0;
    ++arena;
    return (void*)&arena;
}
void vmem_destroy(vmem_t *a)
{
    CHECK(!locks && !rw && a == (void*)&arena && arena);
    --arena;
}
void *vmem_xalloc(vmem_t *a,size_t n,size_t al,size_t ph,size_t nc,void *lo,void *hi,int flags)
{
    CHECK(a == (void*)&arena && !range && !locks && !rw && n == 12288 && al == 0x200000);
    ++range;
    return (void*)0x200000;
}
void vmem_free(vmem_t *a,void *p,size_t n)
{
    CHECK(!locks && !rw);
    if (a == (void*)&arena) {
        CHECK(range && !returned && p == (void*)0x200000 && n == 12288);
        ++returned;
    } else {
        CHECK(a == unit.immu_did_arena && p == (void*)7 && n == 1 && did);
        --did;
    }
}
/* Emulate the device's QI completion only. Check the actual descriptors
 * including old DID 1, new DID 7, wrapping and distinct wait addresses. */
void immu_regs_put64(immu_t *u, uint_t r, uint64_t value)
{
    unsigned slot = (254 + 3*posts) & 255;
    unsigned w = (posts + 1) % 4;
    unsigned domain = posts ? 7 : 1;
    if (posts == 4) {
        /* Revocation already completed. This separate domain DR+DW must
         * happen with the context absent, after the fabric observation. */
        CHECK(u == &unit && r == 0x88 && rw == 1 && locks == 5);
        CHECK(value == ((slot+2)&255)*16 && status[0] == 2 && status[4] == 1);
        CHECK(ce.lo == 0x4000 && ce.hi == 0x712 - (unit.immu_dvma_nlevels == 3));
        CHECK(ring[slot].lo == 0x700e2 && !ring[slot].hi);
        CHECK(ring[(slot+1)&255].lo == 0x200000065ULL &&
            ring[(slot+1)&255].hi == 0x2010);
        ++posts;
        reg[r/4] = reg[0x80/4] = value;
        if (scenario != 90) status[4] = 2;
        if (scenario == 91) status[4] = 3;
        if (scenario == 92) status[0] = 1;
        if (scenario == 93) ce.lo |= 1;
        if (scenario == 94) ring[slot].lo &= ~0x40ULL;
        if (scenario == 95) ring[slot].lo &= ~0x80ULL;
        if (scenario == 96) ring[(slot+1)&255].hi -= 4;
        if (scenario == 97) reg[0x80/4] -= 16;
        return;
    }
    CHECK(u == &unit && r == 0x88 && posts < 4 && rw == 1 && locks == 5);
    CHECK(value == ((slot+3)&255)*16 && status[w] == 1);
    CHECK(ce.lo == (!posts ? 0x5000 : (posts == 3 ? 0x4000 : 0x4001)));
    CHECK(ce.hi == (posts ? 0x712 : 0x10a) - (unit.immu_dvma_nlevels == 3));
    CHECK(ring[slot].lo == (0x1000000031ULL | (domain<<16)) && !ring[slot].hi);
    CHECK(ring[(slot+1)&255].lo == (0xe2 | (domain<<16)) && !ring[(slot+1)&255].hi);
    CHECK(ring[(slot+2)&255].lo == 0x200000065ULL && ring[(slot+2)&255].hi == 0x2000+4*w);
    posts++;
    reg[r/4] = reg[0x80/4] = value;
    if (scenario != 40+posts) status[w] = 2;
    if (scenario == 45 && posts == 1) metadata[7] ^= 4096;
    if (scenario == 46 && posts == 2) entries[255][255] = ce;
    if (scenario == 47 && posts == 3) mem[2][4] = mem[2][0];
}
static int frame(dev_info_t *d, const npe_panel_t *p, uint64_t *value)
{
    CHECK(!locks && !rw && d == (void*)&dev && p == &panel);
    CHECK(cold.activated ? (!depth && posts == 4 && rec->nr_stage == 6) : depth == 2);
    *value = ++frames;
    if (scenario == 5 && frames == 2) --*value;
    if (scenario == 6 && frames == 1) ptes[2249] ^= 4096;
    if (scenario == 7 && frames == 2) panel.display.command = 6;
    if (scenario == 8 && frames == 2) metadata[7] ^= 1;
    if (scenario == 9 && frames == 2) entries[255][255] = (hw_rce_t){0x6001,0x712};
    if (scenario == 10 && frames == 2) top[511] = 1;
    if (scenario == 11 && frames == 2) links[511] = &unity;
    if (frames == 4) {
        uint64_t receipt;
        CHECK(rec->nr_grant && !rec->nr_thread && !cold.activated);
        CHECK(i_ddi_npe_retire_v2(d,rec->nr_grant,rec->nr_gen,0,&receipt) && !receipt);
        CHECK(i_ddi_npe_buffer_v1(d,rec->nr_grant,rec->nr_gen,words,3072,B_FALSE));
        CHECK(!maps && !range && !rec->nr_buffer && !rec->nr_stage);
        if (scenario == 52) entries[255][255] = ce;
        if (scenario == 53) audit->na_revoked = 1;
    }
    return (scenario == 12 || (scenario == 48 && frames == 3) ||
        (scenario == 68 && frames == 5));
}
static int event(const void *p,npe_sample_t *s,unsigned kind)
{
    CHECK(!locks && !rw);
    int boot = !rec->nr_gen;
    CHECK(boot ? (depth == 2 && !posts) : (!depth && rec->nr_stage == 6));
    if (!boot) retired++;
    *s=(npe_sample_t){.dip=(void*)&dev,.owner=boot?(void*)&panel:rec->nr_grant,.origin=p,
        .gen=boot ? 11 : rec->nr_gen,.serial=++serial[kind],.screen=11,.did=boot?1:7,.sid=16,
        .kind=kind,.completed=kind==1?15:112};
    if (scenario == 13 && kind == 1) --s->completed;
    if (scenario == 14 && kind == 2) s->serial = 9;
    if (scenario == 15 && kind == 2) --s->screen;
    return 0;
}
static int engine(const void *p,npe_sample_t *s){return event(p,s,1);}
static int fabric(const void *p,npe_sample_t *s){return event(p,s,2);}
static int consume(dev_info_t *d, void *arg)
{
    CHECK(d == (void*)&dev && depth == 2 && !locks && !rw && frames == 3 && posts == 2);
    if (scenario == 49) return 22;
    int err = lkpi_npe_accept(d, arg);
    if (scenario == 50) panel.display.command = 6;
    return err;
}
static int start(int test)
{
    scenario = test;
    held = arena = did = used = frames = initialized = retired = 0;
    maps = disposals = range = returned = 0;
    serial[1] = serial[2] = 8;
    listed = hashed = 0;
    __builtin_memset(raw,0,sizeof raw);
    __builtin_memset(status,0,sizeof status);
    init();
    route();
    dev.devi_iommulib_handle = 0;
    dev.devi_node_state = parent.devi_node_state = DS_READY;
    history((void *)&dev, test >= 83 ? 0 : test);
    iommulib_list = &iu;
    iu = (iommulib_unit_t){.ilu_unitid=1,.ilu_data=&unit,.ilu_dip=unit.immu_dip};
    unit.immu_iommulib_handle = &iu;
    unit.immu_dvma_coherent = 1;
    unit.immu_did_arena = (void*)&did;
    unit.immu_pgtable_cache = (void*)&mem;
    reg[2] = unit.immu_regs_cap |= (47ULL<<16)|(4<<8);
    shared.dom_maptype = IMMU_MAPTYPE_UNITY;
    shared.dom_immu = &unit;
    id.imd_domain = 0;
    id.imd_ddip = 0;
    id.imd_dvma_flags = IMMU_FLAGS_UNITY;
    asr.hwpg_vaddr = (void*)top;
    asr.swpg_next_array = links;
    ce = (hw_rce_t){0x5001,0x10a};
    panel=(npe_panel_t){.driver=&co,.observe=frame,.naux=1,
        .aux={{0x1000000,0x81000000,metadata,8}},
        .display={.id=0x46d48086,.subid=0x80391e50,.bdf=16,
        .command=2,.command_after=2,.bus={0x10000000,0x20000000},
        .cpu={0x40000000,0x50000000},.size={0x1000000,0x10000000},.limit=0xffffffff,
        .stolen=0x80000000,.stolen_bytes=0x2000000,.fb=0x80100000,
        .width=1200,.height=1920,.pitch=4800,.bpp=32,.ggtt=ptes,.pages=2250,
        .screen=11,.next_screen=11,.isolated_screen=11,
        .engine={&co,engine,8},.fabric={&unit,fabric,8}}};
    for(int k=0;k<2250;k++)ptes[k]=panel.display.fb+k*4096+1;
    for(int k=0;k<8;k++)metadata[k]=0x81000001+k*4096;
    if (test >= 83) {
        reg[2] = unit.immu_regs_cap = (3ULL<<54) | (38ULL<<16) | (2<<8);
        unit.immu_dvma_nlevels = 3;
        unit.immu_dvma_agaw = 39;
        for (int j=0;j<256;j++) for(int k=0;k<256;k++) entries[j][k].hi = 0x109;
    }
    switch(test) {
    case 16: id.imd_use_premap=1;break;
    case 17: dev.devi_iommulib_handle=(void*)&iu;break;
    case 18: id.imd_domain=&shared;break;
    case 19: ce.hi|=16;break;
    case 20: panel.aux[0].offset=4096;break;
    case 21: panel.aux[0].pa=panel.display.fb;break;
    case 22: panel.naux=9;break;
    case 23: panel.naux=2;panel.aux[1]=panel.aux[0];break;
    case 24: panel.display.fabric.cookie=&co;break;
    case 25: panel.driver=&po;break;
    case 26: hd.dr_include_all=1;break;
    case 27: unit.immu_regs_cap|=128;break;
    case 28: iu.ilu_data=&other;break;
    case 29: dev.devi_npe_audit.na_reader=1;break;
    case 30: unit.immu_offer=&po;break;
    case 31: shared.dom_maptype=IMMU_MAPTYPE_XLATE;break;
    case 32: entries[255][255].lo=0x4001;break;
    case 33: dev.devi_npe_audit.na_config=1;break;
    case 34: panel.display.command=panel.display.command_after=6;break;
    case 35: panel.aux[0].pages=129;break;
    case 36: panel.display.isolated_screen=0;break;
    case 37: id.imd_dvma_flags=0;break;
    case 38: panel.observe=0;break;
    case 39: id.imd_devfunc=17;break;
    case 54: asr.hwpg_paddr=0x1000;break;
    case 55: asr.hwpg_paddr=0x2000;break;
    case 56: asr.hwpg_paddr=0x80100000;break;
    case 57: asr.hwpg_paddr=0x40000000;break;
    case 58: asr.hwpg_paddr=0x10000000004000ULL;break;
    case 59: asr.hwpg_paddr=0x50000000;break;
    case 84: unit.immu_dvma_agaw=48;break;
    case 85: reg[2]=unit.immu_regs_cap|=4<<8;break;
    }
    return npe_display_isolate((void*)&parent,(void*)&dev,&panel,consume,fixture((void*)&dev,0));
}
static int send_data(boolean_t finish)
{
    return i_ddi_npe_buffer_v1((void*)&dev,rec->nr_grant,rec->nr_gen,words,3072,finish);
}
int main(void)
{
    for (int i=1;i<=82;i++) {
        if ((i>=40 && i<54) || (i>=60 && i<69)) continue;
        CHECK(start(i));
        CHECK(!locks && !depth && !rw && !refs && !posts && !listed && !hashed &&
            !used && !held && !did && !arena && !initialized && !iu.ilu_ref &&
            !audit->na_isolation && !rec->nr_grant);
    }
    outprint("UNITY: 59 PCI history, allocation, owner, panel, alias and topology refusals before publication\n");
    for (int i=40;i<=53;i++) {
        int error = start(i);
        if (i==43 || i==44 || i==47) {
            CHECK(!error);
            if(i==44) {
                CHECK(!send_data(B_FALSE) && !advance(1,rec->nr_gen) && !advance(2,rec->nr_gen));
                CHECK(advance(3,rec->nr_gen));
            } else CHECK(send_data(B_FALSE));
        } else CHECK(error);
        if (i == 51) CHECK(!posts);
        CHECK(audit->na_quarantine && !locks && !depth && !rw && !refs && listed &&
            used && held && did && arena && initialized && iu.ilu_ref==1 &&
            audit->na_isolation && !disposals && !returned);
    }
    outprint("XLATE: 14 post-publication faults including all four WAIT timeouts retained backing\n");
    for (int i=60;i<68;i++) {
        CHECK(!start(i) && cold.activated && send_data(B_FALSE));
        CHECK(!rec->nr_buffer && !rec->nr_stage && !maps && !top[0] &&
            !links[0] && posts == 2 && disposals == 63 && returned == 1);
    }
    outprint("Eight payload PA collisions refused before publication\n");
    for (int i=0;i<6;i++) {
        CHECK(!start(0) && !send_data(B_FALSE));
        if (i==0) metadata[7] ^= 4096;
        if (i==1) ptes[2249] ^= 1;
        if (i==2) panel.display.next_screen++;
        if (i==3) dev.devi_iommulib_handle=(void*)&iu;
        if (i==4) top[0] = payload.edge[0] |= 128;
        if (i==5) mem[2][0] = payload.edge[3] |= (1ULL << 63);
        CHECK(advance(0,rec->nr_gen) && advance(1,rec->nr_gen) && posts==3);
        CHECK(!disposals && !returned && !locks && !depth && !rw);
    }
    outprint("Six late panel/handle/descriptor changes refused before STOP\n");
    CHECK(!start(68) && !send_data(B_FALSE));
    for (int j=1;j<=3;j++) CHECK(!advance(j,rec->nr_gen));
    CHECK(advance(4,rec->nr_gen) && advance(5,rec->nr_gen) && send_data(B_TRUE));
    CHECK(frames==5 && posts==4 && audit->na_quarantine && !disposals && !returned);
    outprint("DRAIN loss of independent scanout retains all pages after revoke\n");
    CHECK(start(84) && !held && !posts && !listed);
    CHECK(start(85) && !held && !posts && !listed);
    for (int test=83;test<=88;test++) {
        if (test==84 || test==85) continue;
        CHECK(!start(test) && !send_data(B_FALSE) && used==6 && posts==3);
        CHECK(cold.levels==3 && !payload.page[0] && links[0]==&pool[0] &&
            next_pages[0][1]==&pool[1] && mem[1][0]==0x302003);
        if (test==86) payload.levels=4;
        if (test==87) payload.link[0]=links;
        if (test==88) unit.immu_dvma_nlevels=4;
        if (test!=83) {
            CHECK(advance(1,rec->nr_gen) && !disposals && !returned);
            continue;
        }
        for (int j=1;j<=5;j++) CHECK(!advance(j,rec->nr_gen));
        CHECK(!send_data(B_TRUE) && send_data(B_TRUE) && posts==5 &&
            disposals==31 && returned==1 && !maps && !links[0] && !top[0]);
    }
    outprint("39-bit XLATE: 2 descriptors + 3 data pages, wrong SAGAW/AGAW, stale width or unexpected top edge rejected\n");
    for (int i=90; i<=99; ++i) {
        CHECK(!start(0) && !send_data(B_FALSE));
        for (int j=1; j<=3; ++j) CHECK(!advance(j,rec->nr_gen));
        scenario = i;
        if (i==98) status[4] = 2;
        if (i==99) {
            CHECK(!advance(4,rec->nr_gen) && posts==5);
            status[4] = 1;
            CHECK(advance(5,rec->nr_gen));
        } else {
            CHECK(advance(4,rec->nr_gen) && posts==(i==98 ? 4 : 5));
        }
        CHECK(audit->na_quarantine && !disposals && !returned && !depth &&
            !rw && !locks && !refs && held && listed && maps);
    }
    outprint("DRAIN: 10 late faults, separate DR/DW WAIT and stale completion rejected, backing retained\n");
    CHECK(!start(0) && published(rec->nr_grant,rec->nr_gen));
    CHECK(held && listed==hashed && listed==id.imd_domain && !dev.devi_iommulib_handle);
    CHECK(!advance(0,rec->nr_gen) && !send_data(B_FALSE));
    CHECK(posts==3 && !retired && used==7);
    for (int j=1;j<=5;j++) CHECK(!advance(j,rec->nr_gen));
    CHECK(!send_data(B_TRUE) && send_data(B_TRUE));
    CHECK(frames==5 && posts==5 && retired==4 && !locks && !depth && !rw && !refs && !maps &&
        disposals==63 && returned==1 && iu.ilu_ref==1 && held && !(ce.lo & 1));
    outprint("RAM only: UNITY -> owned XLATE -> NPE -> LKPI -> private 12 KiB -> STOP, 5 distinct WAIT addresses\n");
    return 0;
}
