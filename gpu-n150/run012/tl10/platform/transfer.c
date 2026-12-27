/* Only RAM observations. Never set nr_offer, nr_grant, nr_idle_gen,
 * nr_qi_gen or nr_drain_gen in this test. */
extern int lkpi_npe_accept(dev_info_t *,void *);
extern void *fixture(dev_info_t *,int);
extern int published(const void *,uint64_t);
extern int advance(unsigned,uint64_t);
static uint64_t ptes[2250], second_level[512];
static pgtable_t *links[512];
static npe_display_t scan;
static int scenario,seen,reads,counts[3];
static npe_retire_t *rec=&dev.devi_npe_audit.na_retire;
static int sample(const void *p,npe_sample_t *s,unsigned kind)
{
    CHECK(!locks && !rw && !depth && rec->nr_stage==6);
    CHECK((kind==1 && !posts) || (kind==2 && posts==1 && counts[1]));
    ++reads;
    ++counts[kind];
    *s=(npe_sample_t){.dip=(void*)&dev,.owner=rec->nr_grant,.origin=p,
        .gen=rec->nr_gen,.serial=9,.screen=11,.did=7,.sid=16,.kind=kind,
        .completed=kind==1?15:112};
    if (counts[kind]==1 && scenario!=53+(int)kind) {
#ifndef BEFORE_WATERMARK
        s->serial=8;
        return 0;
#endif
    }
    if ((scenario==56 && kind==1) || (scenario==58 && kind==2))
        second_level[511]=0x6003;
    if (scenario==57 && kind==2) entries[255][255].lo=0x4001;
    if (scenario>=30 && (unsigned)((scenario-30)/10+1)==kind) {
        switch(scenario%10){
        case 0: return 5;
        case 1: --s->gen;break;
        case 2: s->owner=&parent;break;
        case 3: s->origin=&po;break;
        case 4: s->dip=(void*)&parent;break;
        case 5: --s->did;break;
        case 6: ++s->sid;break;
        case 7: --s->screen;break;
        case 8: --s->completed;break;
        case 9: s->serial=8;break;
        }
    }
    return 0;
}
static int engine(const void *p,npe_sample_t *s){return sample(p,s,1);}
static int fabric(const void *p,npe_sample_t *s){return sample(p,s,2);}
static int consume(dev_info_t *dip, void *arg)
{
    CHECK(dip==(void*)&dev && rec->nr_offer && !rec->nr_grant && depth==2 && !locks);
    ++seen;
    CHECK(npe_display_transfer((void*)&parent,dip,&scan,consume,arg)!=0);
    if(scenario==11)return 22;
    if(scenario==12)return 0;
    int err=lkpi_npe_accept(dip,arg);
    if(scenario==17)scan.screen++;
    if(scenario==18)return 5;
    return err;
}
static int attempt(int i){
    scenario=i;seen=reads=counts[1]=counts[2]=0;
    second_level[511]=i==50?0x6003:0;
    links[511]=i==51?&unity:0;
    asr.hwpg_vaddr=(void*)second_level;
    asr.swpg_next_array=links;
    __builtin_memset(raw,0,sizeof(raw));init();route();
    dev.devi_npe_audit.na_dma_blocked=1;
    dev.devi_node_state=parent.devi_node_state=DS_READY;
    scan=(npe_display_t){.id=0x46d48086,.subid=0x80391e50,.bdf=16,
        .command=2,.command_after=2,.bus={0x10000000,0x20000000},
        .cpu={0x40000000,0x50000000},.size={0x1000000,0x10000000},.limit=0xffffffff,
        .stolen=0x80000000,.stolen_bytes=0x2000000,.fb=0x80100000,
        .width=1200,.height=1920,.pitch=4800,.bpp=32,.ggtt=ptes,.pages=2250,
        .screen=11,.next_screen=11,.isolated_screen=11,
        .engine={&co,engine,8},.fabric={&unit,fabric,8}};
    for(int k=0;k<2250;k++)ptes[k]=scan.fb+k*4096+1;
    switch(i){
    case 1: dev.devi_node_state=DS_ATTACHED;break;
    case 2: dev.devi_state=0x10000;break;
    case 3: id.imd_dvma_flags=~0U;break;
    case 4: dom.dom_maptype=IMMU_MAPTYPE_UNITY;break;
    case 5: scan.isolated_screen=0;break;
    case 6: ptes[2249]^=4096;break;
    case 7: scan.stolen_bytes=4096;break;
    case 8: scan.cpu[0]=scan.cpu[1];break;
    case 9: scan.subid++;break;
    case 10: scan.command|=4;break;
    case 15: blocked=2;break;
    case 16: dev.devi_ref=0x7fffffff;break;
    case 19: entries[255][255]=ce;break;
    case 20: hd.dr_include_all=1;break;
    case 21: scan.fabric.cookie=scan.engine.cookie;break;
    case 22: scan.fabric.read=0;break;
    case 23: tree_busy=2;break;
    case 24: parent.devi_ops=&co;break;
    case 25: unit.immu_offer=&po;break;
    case 26: scan.aperture_offset=~4095ULL;break;
    case 27: scan.command_after=scan.command=6;break;
    case 28: scan.pitch--;break;
    case 52: asr.hwpg_vaddr=0;break;
    case 53: asr.swpg_next_array=0;break;
    case 29: dev.devi_npe_audit.na_revoked=1;break;
    }
    return npe_display_transfer((void*)&parent,(void*)&dev,&scan,consume,fixture((void*)&dev,i));
}
int main(void)
{
    uint64_t last=0;
    #ifdef BEFORE_WATERMARK
    int limit=56;
#else
    int limit=60;
#endif
    for (int i=0;i<limit;i++){
        int err=attempt(i);
        CHECK(!locks && !depth && !rw && !posts && !refs);
        if(i>=50 && i<54){
#ifdef BEFORE_ROOT
            CHECK(!err && rec->nr_grant);
            outprint("Before root check: admitted non-pristine domain case %d (RAM)\n", i);
#else
            CHECK(err && !rec->nr_offer && !unit.immu_offer && !seen);
#endif
            continue;
        }
        if(i>0 && i<30 && i!=17 && i!=18){
            CHECK(err && !rec->nr_offer && !rec->nr_grant && !rec->nr_gen);
            CHECK(!unit.immu_offer || (i==25 && unit.immu_offer==&po));
            CHECK(published(0,0) && co.devo_refcnt==1 && po.devo_refcnt==1);
            continue;
        }
        CHECK(seen==1 && rec->nr_gen>last && rec->nr_grant && unit.immu_offer==rec);
        last=rec->nr_gen;
        CHECK(co.devo_refcnt==2 && po.devo_refcnt==2 && published(rec->nr_grant,last));
        CHECK(immu_quiesce()==-1);
        if(i==17 || i==18){
            CHECK(err && dev.devi_npe_audit.na_quarantine && advance(0,last));
            continue;
        }
        CHECK(!err && !advance(0,last) && !advance(1,last));
#ifdef BEFORE_WATERMARK
        if(i>=54) {
            CHECK(!advance(2,last) && !advance(3,last) && !advance(4,last));
            CHECK(!advance(5,last));
            outprint("Before: a cached response despite the same lease generation was accepted, case %d\n", i);
            continue;
        }
#endif
        if (i>=56) {
            unsigned phase=i==56?2:i==59?5:4;
            for (unsigned j=2;j<phase;j++) CHECK(!advance(j,last));
            if (i==59) links[511]=&unity;
            int rc=advance(phase,last);
#ifdef BEFORE_LATE
            outprint("Before late recheck: case %d rc %d idle %d drain %d\n",
                i,rc,rec->nr_idle_gen!=0,rec->nr_drain_gen!=0);
#else
            CHECK(rc && dev.devi_npe_audit.na_quarantine);
            CHECK(i!=56 || (!rec->nr_idle_gen && !posts));
            CHECK(i==59 || (!rec->nr_drain_gen && !rec->nr_drain_serial));
#endif
            CHECK(!depth && !refs && !locks && !rw);
            continue;
        }
        if((i>=30 && i<40) || i==54){
            CHECK(advance(2,last) && !rec->nr_idle_gen && !posts);
        } else {
            CHECK(!advance(2,last) && rec->nr_idle_gen==last && !advance(3,last));
            CHECK(rec->nr_qi_gen==last && !rec->nr_drain_gen);
            if(i>=40) CHECK(advance(4,last) && !rec->nr_drain_gen);
            else CHECK(!advance(4,last) && rec->nr_drain_gen==last && !advance(5,last) && advance(5,last));
        }
        CHECK(dev.devi_npe_audit.na_quarantine && !depth && !refs && !locks && !rw);
    }
#ifndef BEFORE_ROOT
    outprint("Four extra root refusals PASS.\n");
#endif
#ifndef BEFORE_WATERMARK
    outprint("IDLE and DRAIN stale same-generation refusals PASS.\n");
#ifndef BEFORE_LATE
    outprint("Four late table/alias changes refused, no premature stamps.\n");
#endif
#endif
    outprint("NPE -> LKPI -> IMMU: 50 base RAM schedules. 27 refusals/cancels, 2 retained post-commit, 20 independent event failures, one terminal path. No hardware evidence.\n");
    return 0;
}
