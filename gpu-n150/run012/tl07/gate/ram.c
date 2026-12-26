/* Only a memory fixture for the actual Gate code in ram.py. */
extern int outprint(const char *, ...) __asm__("printf");
extern void quit(int) __asm__("exit") __attribute__((noreturn));
#define CHECK(x) do { if (!(x)) {outprint("FAIL %d %s\n", __LINE__, #x); quit(1);} } while (0)
static qinv_dsc_t ring[256] __attribute__((aligned(4096)));
static uint32_t status[256] __attribute__((aligned(4096)));
static qinv_t q;
static immu_t unit;
static pgtable_t root;
static hw_rce_t entries[256][256];
#define ce entries[0][16]
static struct dev_info dev, parent;
static uint64_t reg[64];
static int mode, locks, posts, timecount, blocked;
static struct devnames drivers[3];
static struct dev_ops po, co;
struct dev_ops nodev_ops, mod_nodev_ops;
struct devnames *devnamesp = drivers;
static struct dev_ops *installed[3]={0,&po,&co};
struct dev_ops **devopsp = installed;
int driver_active(major_t major){ return major==1||major==2; }
void membar_enter(void){__atomic_thread_fence(__ATOMIC_ACQUIRE);}
boolean_t immu_qinv_enable = B_TRUE;
int mutex_tryenter(kmutex_t *m) {
    if (blocked && m == &q.qinv_table.qinv_mem_lock) return 0;
    if (blocked==2 && m==&drivers[2].dn_lock) return 0;
    locks++; return 1;
}
void mutex_enter(kmutex_t *m) { locks++; }
void mutex_exit(kmutex_t *m) { CHECK(locks>0); locks--; }
void membar_producer(void) { __atomic_thread_fence(__ATOMIC_RELEASE); }
void membar_consumer(void) { __atomic_thread_fence(__ATOMIC_ACQUIRE); }
hrtime_t gethrtime(void) { return (++timecount)*10000LL; }
uint32_t immu_regs_get32(immu_t *u, uint_t r) { CHECK(u==&unit); return reg[r/4]; }
uint64_t immu_regs_get64(immu_t *u, uint_t r) { CHECK(u==&unit); return reg[r/4]; }
void immu_regs_put64(immu_t *u, uint_t r, uint64_t v) {
    CHECK(u==&unit && r==0x88 && v==0x10 && (locks==3||locks==5));
    CHECK(ce.lo==0x4000 && ce.hi==0x712 && status[0]==1);
    CHECK(ring[254].lo==0x1000070031ULL && ring[254].hi==0);
    CHECK(ring[255].lo==0x700e2 && ring[255].hi==0);
    CHECK(ring[0].lo==0x200000065ULL && ring[0].hi==0x2000);
    CHECK(!ring[1].lo && !ring[253].lo);
    posts++;
    reg[r/4]=v;
    if (mode!=2) reg[0x80/4]=v;
    if (mode==3) reg[0x34/4]=16;
    if (mode==4) reg[0x20/4]=0x9000;
    if (mode==7) ce.hi^=2;
    if (mode==5) ce.lo|=1;
    if (mode!=1) status[0]=mode==6?3:2;
}
int i_ddi_devi_attached(dev_info_t *d) {return 1;}
int servicing_interrupt(void) {return 0;}
static struct dev_info host_root_dip;
static immu_t other;
static pgtable_t asr, unity, tables[256];
static hw_rce_t roots[256], slots[256];
static domain_t dom, shared;
static immu_devi_t id;
static dmar_table_t tbl;
static drhd_t hd;
static uchar_t raw[72];
static int refs, depth, rw, tree_busy;
kmutex_t immu_lock;
list_t immu_list;
boolean_t immu_setup=B_TRUE, immu_running=B_TRUE, immu_enable=B_TRUE;
void *list_head(list_t *l) {
    if(l==&immu_list) return &other;
    if(l==&unit.immu_domain_list) return &dom;
    CHECK(l==&tbl.tbl_drhd_list[0]);return &hd;
}
void *list_next(list_t *l,void *v){ return l==&immu_list && v==&other ? &unit:0; }
static domain_t *bdf_domain_lookup(immu_devi_t *p){CHECK(p==&id);return &dom;}
immu_devi_t *immu_devi_get(dev_info_t *d){CHECK(d==(void*)&dev);return &id;}
void rw_enter(krwlock_t *l,krw_t mode){CHECK(0);}
int rw_tryenter(krwlock_t *l,krw_t mode){ CHECK(!rw&&l==&unit.immu_ctx_rwlock);rw=1;return 1; }
void rw_exit(krwlock_t *l){ CHECK(rw);rw=0; }
void immu_regs_wbf_flush(immu_t *u){CHECK(0);}
void immu_regs_shutdown(immu_t *u){CHECK(0);}
void immu_regs_suspend(immu_t *u){CHECK(0);}
int ndi_dev_is_persistent_node(dev_info_t *d){return d==(void*)&dev;}
void ndi_hold_devi(dev_info_t *d){CHECK(depth==2);refs++;}
void ndi_rele_devi(dev_info_t *d){CHECK(depth==2&&refs);refs--;}
dev_info_t *ddi_get_parent(dev_info_t *d){return (void*)((struct dev_info*)d)->devi_parent;}
int ndi_devi_tryenter(dev_info_t *d){
    struct dev_info *n=(void*)d;
    CHECK(!locks&&((!depth&&n==&host_root_dip)||(depth==1&&n==&parent)));
    if (tree_busy==depth+1) return 0;
    n->devi_flags|=1;n->devi_busy_thread=threadp();depth++;return 1;
}
void ndi_devi_exit(dev_info_t *d){
    struct dev_info *n=(void*)d;
    CHECK(!locks&&!refs&&((depth==1&&n==&host_root_dip)||(depth==2&&n==&parent)));
    n->devi_flags&=~1u;n->devi_busy_thread=0;depth--;
}
static void route(void) {
    CHECK(!refs&&!depth&&!rw&&!locks);
    tree_busy=0;
    parent=(struct dev_info){.devi_parent=&host_root_dip};
    dev.devi_parent=&parent;
    dev.devi_ref=parent.devi_ref=1;
    dev.devi_major=2; parent.devi_major=1;
    dev.devi_ops=&co; parent.devi_ops=&po;
    co.devo_refcnt=po.devo_refcnt=1;
    dev.devi_iommulib_handle=(void*)&unit;
    unit.immu_iommulib_handle=(void*)&unit;
    unit.immu_dip=(void*)&host_root_dip;
    unit.immu_regs_handle=(void*)&unit;
    unit.immu_regs_addr=(void*)reg;
    unit.immu_regs_cmdval=0x84000000;
    unit.immu_dvma_setup=unit.immu_dvma_running=B_TRUE;
    unit.immu_regs_setup=unit.immu_regs_running=B_TRUE;
    other.immu_regs_running=B_TRUE;
    unit.immu_dvma_nlevels=4;unit.immu_dvma_agaw=48;unit.immu_max_domains=15;
    unit.immu_retiring_gen=0;
    root.swpg_next_array=(void*)slots;root.hwpg_vaddr=(void*)roots;
    unity.hwpg_paddr=0x5000;asr.hwpg_paddr=0x4000;
    shared=(domain_t){.dom_did=1,.dom_pgtable_root=&unity};
    unit.immu_unity_domain=&shared;
    dom=(domain_t){.dom_maptype=IMMU_MAPTYPE_XLATE,.dom_did=7,
        .dom_dip=(void*)&dev,.dom_pgtable_root=&asr,.dom_immu=&unit};
    id=(immu_devi_t){.imd_dip=(void*)&dev,.imd_domain=&dom,.imd_display=1,
        .imd_ddip=(void*)&dev,.imd_devfunc=16,.imd_pcib_type=IMMU_PCIB_ENDPOINT,.imd_immu=&unit};
    for(int b=0;b<256;b++){
        tables[b].hwpg_vaddr=(char*)entries[b];tables[b].hwpg_paddr=0x100000+b*4096;
        *(pgtable_t**)(slots+b)=&tables[b];
        roots[b].lo=tables[b].hwpg_paddr|1;
        for(int i=0;i<256;i++)entries[b][i]=(hw_rce_t){0x5001,0x10a};
    }
    ce=(hw_rce_t){0x4001,0x712};
    hd=(drhd_t){.dr_dip=unit.immu_dip,.dr_regs=0xfed90000,.dr_immu=&unit};
    unit.immu_dmar_unit=&hd;
    raw[0]='D';raw[1]='M';raw[2]='A';raw[3]='R';raw[4]=72;raw[8]=1;raw[36]=47;
    raw[50]=24;raw[58]=0xd9;raw[59]=0xfe;raw[64]=1;raw[65]=8;raw[70]=2;
    raw[9]=0;unsigned sum=0;for(int n=0;n<72;n++)sum+=raw[n];raw[9]=-sum;
    dmar_table=&tbl;tbl.tbl_raw=dmar_raw=(char*)raw;tbl.tbl_rawlen=72;
    npe_audit_t *a=&dev.devi_npe_audit;
    a->na_parent=(void*)&parent;a->na_sampled=a->na_observed=1;
    a->na_history.nch_id=0x46d48086;a->na_history.nch_bdf=16;
}
static void init(void)
{
    CHECK(!locks);
    __builtin_memset(ring,0,sizeof(ring)); status[0]=0;
    posts=timecount=blocked=mode=0;
    dev=(struct dev_info){0}; unit=(immu_t){0};
    ce=(hw_rce_t){0x4001,0x712};
    root.hwpg_paddr=0x3000;
    unit.immu_retiring_gen=23;unit.immu_ctx_root=&root; unit.immu_qinv=&q;
    q.qinv_table=(qinv_mem_t){.qinv_mem_dma_hdl=(void*)&dev,
        .qinv_mem_acc_hdl=(void*)&parent,.qinv_mem_size=256,
        .qinv_mem_vaddr=(void*)ring,.qinv_mem_paddr=0x1000,
        .qinv_mem_head=254,.qinv_mem_tail=254};
    q.qinv_sync=q.qinv_table;
    q.qinv_sync.qinv_mem_vaddr=(void*)status;
    q.qinv_sync.qinv_mem_paddr=0x2000;
    unit.immu_qinv_setup=unit.immu_qinv_running=B_TRUE;
    unit.immu_flushops=&immu_qinv_flushops;
    reg[0x08/4]=unit.immu_regs_cap=3ULL<<54;
    reg[0x10/4]=unit.immu_regs_excap=3;
    reg[0x20/4]=0x3000;reg[0x1c/4]=0xc4000000U;
    reg[0x34/4]=0;reg[0x80/4]=reg[0x88/4]=254*16;
    reg[0x90/4]=unit.immu_qinv_reg_value=0x1000;
}
extern const void *host_setup(dev_info_t *, uint64_t);
extern int host_path(unsigned, uint64_t, uint64_t *);
static uint64_t receipt;
static int step(uint64_t g,uint_t op){
    receipt=99;
    int e=host_path(op,g,&receipt);
    CHECK(e<=0 && !locks && !rw && !depth && !refs && receipt==(e||!op ? 0 : g));return e;
}
int main(void)
{
    for(int i=1;i<=10;i++) {
        init();
        switch(i){
        case 1:reg[0x80/4]-=16;break;
        case 2:reg[0x34/4]=1;break;
        case 3:reg[0x90/4]|=0x800;break;
        case 4:unit.immu_regs_cap=reg[2]=1ULL<<54;break;
        case 5:unit.immu_regs_excap=reg[4]=2;break;
        case 6:status[0]=2;break;
        case 7:unit.immu_audit_suspended=1;break;
        case 8:blocked=1;break;
        case 9:q.qinv_table.qinv_mem_head=1;break;
        case 10:reg[0x1c/4]&=0x7fffffff;break;
        }
        CHECK(!immu_retire_batch(&unit,&ce,7,23));
        CHECK(!locks&&!posts&&ce.lo==0x4001&&!unit.immu_retired_gen);
    }
    outprint("preflight 10 refusals before context mutation PASS\n");
    for(int i=0;i<=7;i++){
        init(); mode=i;
        CHECK(immu_retire_batch(&unit,&ce,7,23)==(i==0));
        CHECK(!locks&&posts==1&&unit.immu_retired_gen==23);
        if (i==1) CHECK(timecount==101);
        status[0]=2;
        CHECK(!immu_retire_batch(&unit,&ce,7,24)&&posts==1);
    }
    outprint("terminal WAIT wrap + timeout, stale head, fault, root, context, bad word PASS\n");
    for(int i=0;i<=36;i++) {
        init(); route();
        npe_audit_t *a=&dev.devi_npe_audit;
        npe_retire_t *r=&a->na_retire;
        const void *grant=host_setup((void*)&dev,23);
        CHECK(step(23,0)!=0);
        a->na_dma_blocked=1;
        *r=(npe_retire_t){.nr_endpoint=&id,.nr_handle=(void*)&unit,
            .nr_unit=&unit,.nr_domain=&dom,.nr_gen=23,
            .nr_did=7,.nr_root=0x3000,.nr_asr=0x4000,.nr_grant=grant};
        CHECK(i_ddi_npe_retire_v2((void*)&dev,grant,24,0,&receipt)!=0 && !receipt);
        CHECK(co.devo_refcnt==1 && po.devo_refcnt==1);
        if(i==31)dom.dom_maptype=IMMU_MAPTYPE_UNITY;
        if(i==32)id.imd_dvma_flags=IMMU_FLAGS_UNITY;
        if(i==33)r->nr_handle=(void*)&dev;
        if(i==34)r->nr_endpoint=(void*)&dom;
        if(i>=31&&i<=34){CHECK(step(23,0)&&co.devo_refcnt==1&&po.devo_refcnt==1);continue;}
        if(i==25)blocked=2;
        if(i==26)dev.devi_ref=0x7fffffff;
        if(i==27)parent.devi_ops=&co;
        if(i>=25&&i<=27){
            CHECK(step(23,0)&&co.devo_refcnt==1&&po.devo_refcnt==1&&
                parent.devi_ref==1&&!r->nr_child_ops&&!r->nr_parent_ops);
            continue;
        }
        CHECK(!step(23,0) && !step(23,0) && step(24,1) && step(24,5));
        CHECK(co.devo_refcnt==2&&po.devo_refcnt==2&&parent.devi_ref==2&&dev.devi_ref==2);
        if(i==28){parent.devi_ops=&co;CHECK(step(23,1)&&a->na_quarantine);continue;}
        if(i==29){dev.devi_major=1;CHECK(step(23,1)&&a->na_quarantine);continue;}
        if(i==30){co.devo_refcnt=0x7fffffff;CHECK(!step(23,0)&&co.devo_refcnt==0x7fffffff);continue;}
        if(i==1){CHECK(step(23,5)&&a->na_quarantine);continue;}
        if(i==2){r->nr_drain_gen=23;CHECK(step(23,1)&&a->na_quarantine);continue;}
        if(i==3) tree_busy=1;
        if(i==4) tree_busy=2;
        if(i==5) {id.imd_dvma_flags=IMMU_FLAGS_UNITY; CHECK(step(23,1)&&!posts);continue;}
        if(i==6) entries[255][255]=ce;
        if(i==7) raw[9]++;
        if(i>=3&&i<=7){CHECK(step(23,1)&&a->na_quarantine&&!posts&&!unit.immu_retiring_gen);continue;}
        CHECK(!step(23,1)&&unit.immu_retiring_gen==23&&step(23,0));
        CHECK(immu_quiesce()==-1 && !locks && immu_running && !immu_quiesced);
        if(i==8){CHECK(step(23,2)&&a->na_quarantine&&!posts);continue;}
        r->nr_idle_gen=23;
        if(i==9){parent.devi_npe_audit.na_revoked=1;CHECK(step(23,2));continue;}
        CHECK(!step(23,2));
        if(i==10){mode=1;CHECK(step(23,3)&&a->na_quarantine&&posts==1);continue;}
        if(i==11){ce.hi=0x812;CHECK(step(23,3)&&a->na_quarantine&&!posts);continue;}
        CHECK(!step(23,3)&&posts==1);
        if(i==12){CHECK(step(23,4)&&a->na_quarantine);continue;}
        r->nr_drain_gen=23;
        if(i==13){a->na_revoked=1;CHECK(step(23,4));continue;}
        if(i==14){a->na_quarantine=1;CHECK(step(23,4));continue;}
        if(i==15) reg[0x34/4]=16;
        if(i==16) reg[0x20/4]=0x9000;
        if(i==17) unit.immu_audit_suspended=1;
        if(i==18) unit.immu_audit_fault=16;
        if(i==19) ce.lo|=1;
        if(i==20) entries[255][255]=(hw_rce_t){0x4001,0x812};
        if(i==21) status[0]=1;
        if(i==22) q.qinv_sync.qinv_mem_paddr=0xa000;
        if(i>=15&&i<=22){CHECK(step(23,4)&&posts==1&&a->na_quarantine);continue;}
        CHECK(!step(23,4)&&step(23,0));
        if(i==35){unit.immu_audit_fault=16; CHECK(step(23,5)&&a->na_quarantine);continue;}
        if(i==36){unit.immu_audit_suspended=1; CHECK(step(23,5)&&a->na_quarantine);continue;}
        if(i==23){parent.devi_state=0x100; CHECK(step(23,5));continue;}
        if(i==24){dev.devi_state=0x80000; CHECK(step(23,5));continue;}
        CHECK(!step(23,5)&&step(23,5)&&a->na_quarantine&&posts==1);
    }
    outprint("Gate v2: UNITY and changed endpoint refused, 4 pins, no partial pin on contention or overflow, DMAR, full 65536 contexts, suspend veto before first flush, QI, DRAIN recheck and single release PASS (RAM only)\n");
    return 0;
}
