static immu_payload_t record;
static int disposed,contend;
static uint32_t reply[3072];
static int payload(boolean_t finish)
{
    return i_ddi_npe_buffer_v1((void*)&dev,rec->nr_grant,rec->nr_gen,
        finish ? reply : words,3072,finish);
}
void *kmem_zalloc(size_t n,int flags)
{
    CHECK(n==sizeof record && !locks && !rw);
    if (contend) {
        uint64_t stamp=8;
        CHECK(payload(B_FALSE) && payload(B_TRUE));
        CHECK(i_ddi_npe_retire_v2((void*)&dev,rec->nr_grant,rec->nr_gen,1,&stamp) && !stamp);
        CHECK(!posts && !reads && !rec->nr_stage);
    }
    if (oom) return 0;
    __builtin_memset(&record,0,n);
    return &record;
}
void kmem_free(void *p,size_t n)
{
    CHECK(p==&record && n==sizeof record && !disposed && !locks && !rw);
    disposed=1;
}
static void fresh(void)
{
    setup();
    disposed=contend=0;
    __builtin_memset(reply,0,sizeof reply);
}
static void prepare(void)
{
    fresh();
    contend=1;
    CHECK(!payload(B_FALSE));
    CHECK(rec->nr_buffer==&record && rec->nr_buffer_gen==rec->nr_gen);
    CHECK(used==6 && !freed && !returned && !disposed && !reads && !posts);
    CHECK(payload(B_FALSE) && payload(B_TRUE) && !advance(0,rec->nr_gen));
    CHECK(links[0]==pool && next_pages[0][1]==pool+1 && next_pages[1][1]==pool+2);
    for (unsigned j=0;j<3;j++) {
        CHECK(mem[2][j]==(0x303003+j*4096));
        CHECK(!__builtin_memcmp(mem[j+3],words+1024*j,4096));
    }
}
static void held(void)
{
    CHECK(!freed && !returned && !disposed && rec->nr_buffer==&record);
    CHECK(!locks && !rw && !depth && !refs);
    for (unsigned i=0;i<3072;i++) CHECK(!reply[i]);
}
extern int dormant(uint32_t *,size_t);
int main(void)
{
    for (int test=0;test<4;test++) {
        fresh();
        if(test==1) scenario=30;
        if(test==2) mode=1;
        if(test==3) scenario=40;
        __builtin_memcpy(reply,words,sizeof words);
        CHECK(dormant(reply,3071));
        CHECK((dormant(reply,3072)==0)==(test==0));
        CHECK(dormant(reply,3072) && !__builtin_memcmp(words,reply,sizeof words));
        CHECK(!locks && !rw && !refs && !depth);
        if (!test) CHECK(disposed && returned==1 && freed==63 && reads==4 && posts==1);
        else CHECK(!disposed && !returned && !freed && rec->nr_buffer);
    }
    outprint("LKPI dormant: immutable copy, terminal consume and refusal of repeated input. IDLE/QI/DRAIN faults retained.\n");
    for(int fail=0;fail<8;fail++) {
        fresh();
        if (fail==6) reserved=1;
        else if (fail==7) oom=1;
        else limit=fail;
        CHECK(payload(B_FALSE) && !rec->nr_buffer && !rec->nr_buffer_gen);
        CHECK(disposed==!oom && !rec->nr_thread && !rec->nr_stage && !links[0] && !second_level[0]);
        CHECK(range==returned && freed==((1U<<used)-1) && !reads && !posts);
        CHECK(!advance(0,rec->nr_gen));
    }
    outprint("8 unpublished allocation rollbacks, no retained DMA or stale link\n");
    /* Each of the seven boundaries independently rechecks unknown leaf data,
     * dangling software pointers and permissions. Never consume a stamp. */
    for (unsigned step=0;step<7;step++)
        for(int damage=0;damage<12;damage++){
            prepare();
            for(unsigned k=1;k<step;k++) CHECK(!advance(k,rec->nr_gen));
            switch(damage) {
            case 0: mem[2][3]=mem[2][1];break;
            case 1: next_pages[1][15]=&unity;break;
            case 2: mem[0][1]^=1;break;
            case 3: mem[2][1]^=4096;break;
            case 4: pool[4].hwpg_paddr+=4096;break;
            case 5: --record.gen;break;
            case 6: ++record.did;break;
            case 7: record.grant=&po;break;
            case 8: entries[255][255].lo=0x4001;break;
            case 9: rec->nr_screen=0;break;
            case 10: rec->nr_token.command|=4;break;
            case 11: rec->nr_buffer_gen--;break;
            }
            if(step!=6) CHECK(advance(step,rec->nr_gen));
            CHECK(payload(B_TRUE));
            held();
        }
    outprint("7 phase boundaries x 12 stale/extra mappings and owner changes retained all pages\n");
    for (int fail=0;fail<5;fail++) {
        prepare();
        uint64_t gen=rec->nr_gen;
        CHECK(!advance(1,gen));
        if(fail==0) scenario=30;
        if(fail==1) mode=1;
        if(fail==2) scenario=40;
        if(fail==3) scenario=55;
        unsigned stop=fail==0?2:fail==1?3:fail==4?5:4;
        for(unsigned j=2;j<stop;j++) CHECK(!advance(j,gen));
        if(fail==4) dev.devi_npe_audit.na_revoked=1;
        CHECK(advance(stop,gen) && payload(B_TRUE));
        held();
    }
    outprint("IDLE, QI timeout, DRAIN failure/stale, owner loss: no early release\n");
    mode=0;
    prepare();
    uint64_t gen=rec->nr_gen;
    /* CPU oracle only, not a GPU execution receipt. */
    ((uint32_t*)mem[4])[511]^=0x37a12f;
    for(unsigned j=1;j<=5;j++){
        CHECK(!advance(j,gen));
        CHECK(rec->nr_stage==j && (j==5 || payload(B_TRUE)));
        held();
    }
    CHECK(reads==4 && posts==1 && rec->nr_drain_gen==gen);
    CHECK(i_ddi_npe_buffer_v1((void*)&dev,rec->nr_grant,gen-1,reply,3072,B_TRUE));
    CHECK(i_ddi_npe_buffer_v1((void*)&dev,rec->nr_grant,gen,reply,3071,B_TRUE));
    held();
    CHECK(!payload(B_TRUE) && !rec->nr_buffer && rec->nr_buffer_gen==gen);
    for(unsigned i=0;i<3072;i++) CHECK(reply[i]==(words[i]^(i==1535?0x37a12f:0)));
    CHECK(payload(B_TRUE) && payload(B_FALSE) && disposed && returned==1 && freed==63);
    for(unsigned i=0;i<512;i++) CHECK(!second_level[i] && !links[i]);
    outprint("CPU RAM only: NPE -> LKPI -> 3 private tables + 12 KiB -> SEAL -> IDLE -> QI -> DRAIN -> CONSUMED -> 3072 words -> 6 returns exactly once\n");
    return 0;
}
