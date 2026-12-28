    const uint64_t va[9]={@VA@};
    const uint64_t fl[9]={@FLAGS@};
    const unsigned pages[9]={@PAGES@};
    Object bo[9]{};
    unsigned over=0, tot=0;
    for(unsigned i=0;i<9;i++){
        Gem g{pages[i]*4096ULL,0,0};
        assert(run(Create,g)==B_OK);
        bo[i]={g.handle,0,0,0,va[i],fl[i],{}};
        if(va[i]+g.size>gtt.value){++over;tot+=pages[i];}
    }
    assert(over==5 && tot==549);
    Pair fence{};
    assert(run(SyncCreate,fence)==B_OK);
    Pair sig{fence.id,2};
    ExecBuffer eb{uintptr_t(bo),9,0,768,0,0,1,uintptr_t(&sig),0xc1801,ctx.id,0};
    assert(run(Exec,eb)==B_BAD_VALUE && submitted==0);
    printf("unaltered VA: B_BAD_VALUE, reached=0, out of range: %u BO / %u pages\n",over,tot);
    for(unsigned i=0;i<9;i++) if(va[i]+4096ULL*pages[i]>gtt.value) bo[i].va=0x300000000ULL+i*0x400000ULL;
    for(unsigned i=0;i<9;i++) if(bo[i].va!=va[i]){
        const auto local=bo[i].va;
        bo[i].va=va[i];
        assert(run(Exec,eb)==B_BAD_VALUE && submitted==0);
        printf("single original high address BO %u: B_BAD_VALUE\n",i);
        bo[i].va=local;
    }
    printf("synthetic 39-bit placement, original flags: ");
    assert(run(Exec,eb)==B_NOT_SUPPORTED && submitted==1 && mask==0x10a);
    bo[1].flags&=~4ULL;
    printf("synthetic 39-bit placement, BO1 without WRITE: ");
    assert(run(Exec,eb)==B_NOT_SUPPORTED && submitted==2 && mask==0x108);
    assert(run(Query,receipt)==B_OK && !receipt.submitted && !receipt.completed);
    assert(NativeRcsFile::release(file)==B_OK);
    for(auto parea:areas) assert(!parea);
    puts("PASS metadata only; zero jobs queued, GPU NOT RUN");
}
