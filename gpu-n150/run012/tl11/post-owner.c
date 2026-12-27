/* Independent static/RAM-only test for TL10. No devices or actual DMA.
   Exercise revalidation after the nexus handoff, before and during SEAL. */
int main(void)
{
    for (unsigned phase=0;phase<=1;phase++) {
        for (unsigned mode=0;mode<4;mode++) {
            second_level[511]=0;
            links[511]=0;
            CHECK(attempt(0)==0 && seen==1 && rec->nr_grant);
            uint64_t gen=rec->nr_gen;
            CHECK(gen && published(rec->nr_grant,gen));
            if (phase) CHECK(advance(0,gen)==0);
            /* The fixture only models presence of a nonempty root.
               It does not construct an owned production page table. */
            if (mode & 1) second_level[511]=0x6003;
            if (mode & 2) links[511]=&unity;
            int rc=advance(phase,gen);
            outprint("phase=%u mode=%u rc=%d reads=%d posts=%d\n",phase,mode,rc,reads,posts);
            CHECK(!locks && !rw && !depth && !refs && !reads && !posts);
            CHECK(!rec->nr_qi_gen && !rec->nr_drain_gen);
            if(mode) CHECK(rc==(phase ? -5 : -16));
            else CHECK(rc==0);
        }
    }
    outprint("RAM only: 2 clean controls and 6 nonempty-root rechecks completed.\n");
    return 0;
}
