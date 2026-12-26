static int probe(struct pci_dev *p,const struct pci_device_id *match) {
#ifdef LKPI_TWO_PHASE
    if(!generic && !busy && rc==1) return lkpi_pci_probe_permitted(p) ?: rc;
#endif
    if(!busy) return rc;
    return lkpi_pci_probe_permitted(p) ?: lkpi_pci_busmaster_claim(p);
}
static void *contend(void *arg) {
    struct pci_dev *p=arg;
    assert(lkpi_pci_busmaster_claim(p)==-EALREADY);
    assert(!lkpi_pci_busmaster_owned(p));
    assert(lkpi_pci_busmaster_release(p,true)==-EPERM);
    pci_disable_device(p);
    lkpi_pci_teardown_block(p);
    assert(!lkpi_pci_busmaster_quarantined(p));
    assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==DDI_FAILURE);
    return NULL;
}
static void race(struct pci_dev *p) {
    pthread_t th[8];
    for(int i=0;i<8;i++) assert(!pthread_create(&th[i],NULL,contend,p));
    for(int i=0;i<8;i++) assert(!pthread_join(th[i],NULL));
}
static void remove_cb(struct pci_dev *p) {
    removals++;
#ifdef LKPI_TWO_PHASE
    if(generic) {
        assert(!lp0->lp_probe_started && !lp0->lp_cmd_thread);
        assert(lkpi_pci_probe_permitted(p)==-EBUSY);
        assert(lkpi_pci_busmaster_claim(p)==-EPERM);
        assert(!reads && !writes && !holds);
    }
#endif
    if (busy) {
        assert(lkpi_pci_busmaster_owned(p));
        race(p);
        if (lost) assert(lkpi_pci_busmaster_release(p,true)==-EIO);
        else assert(!lkpi_pci_busmaster_release(p,true));
    }
}
static struct pci_dev *fresh(void) {
    cmd=2; nohold=reads=writes=faulty=post=lost=status=holds=nofm=0;
    struct lkpi_pdev *l=lkpi_pci_new(&node,false);
    l->lp_cmd_thread=curthread;
    return &l->lp_pdev;
}
static void discard(void) {
#ifndef LKPI_TWO_PHASE
    mutex_destroy(&lp0->lp_lock);
#endif
    mutex_destroy(&lp0->lp_cmd_lock);
    free(lp0); /* End synthetic scenario, outside the tested release path. */
}
static bool close_once(struct lkpi_pdev *lp) {
#ifdef LKPI_TWO_PHASE
    struct drm_device *drm=NULL;
    lp->lp_busy_thread=curthread;
    lp->lp_removed=true;
    return lkpi_pci_close_config(lp,&drm);
#else
    return lkpi_pci_close_config(lp);
#endif
}
int main(int argc,char **argv) {
    drv=(struct pci_driver){.name="mock",.probe=probe,.remove=remove_cb};
#ifdef LKPI_TWO_PHASE
    /* Separate processes: a quarantined wrapper is terminal. */
    if(argc==2) {
        cmd=2;
        if(!strcmp(argv[1],"post-remove")) {
#ifdef LKPI_REVOKE_REQUIRED
            /* c893 can exercise the post-remove veto only via generic attach. */
            generic=no_grant=true;
            const int expected_holds=0;
#else
            const int expected_holds=1;
#endif
            rc=1;
            assert(!lkpi_pci_attach(&node,DDI_ATTACH,&drv));
            blocked=1;
            assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==DDI_FAILURE);
            blocked=0;
            assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==DDI_FAILURE);
            assert(removals==1 && releases==1 && !puts_n && !nfree && holds==expected_holds);
            assert(lp0->lp_removed && lkpi_pci_busmaster_quarantined(&lp0->lp_pdev));
            puts("PASS post-remove veto irreversible, retained owner");
            return 0;
        }
        generic=true;
        no_grant=strcmp(argv[1],"unused-grant")!=0;
        rc=1;
        assert(!lkpi_pci_attach(&node,DDI_ATTACH,&drv));
        assert(!lp0->lp_probe_started && !holds && !reads && !writes);
        assert((lp0->lp_grant==NULL)==no_grant);
        if(!strcmp(argv[1],"generic")) {
            assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==DDI_SUCCESS);
            assert(removals==1 && releases==1 && nfree==1 && puts_n==1);
            assert(!unmap && !holds && !reads && !writes && list_empty(&lkpi_pci_devs));
            puts("PASS generic +1 without grant, no command access in remove");
            return 0;
        }
        if(!strcmp(argv[1],"map-pin")) lp0->lp_map_users=1;
        else if(!strcmp(argv[1],"mutated")) lp0->lp_mutated=true;
        else if(!strcmp(argv[1],"pending-dma")) dma_idle=false;
#ifdef LKPI_REVOKE_REQUIRED
        else if(!strcmp(argv[1],"pending-irq")) lp0->lp_pdev.lkpi_irq=&node;
#endif
        else assert(!no_grant);
        assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==DDI_FAILURE);
        assert(removals==1 && !releases && !nfree && !puts_n && !holds);
        assert(!reads && !writes && lp0->lp_removed && lp0->lp_closed);
        assert(!lp0->lp_devres_started && !lp0->lp_releasable);
        assert(lkpi_pci_busmaster_quarantined(&lp0->lp_pdev));
        printf("PASS generic +1 refused teardown with %s\n",argv[1]);
        return 0;
    }
#endif
    for(int i=0;i<10;i++) {
        struct pci_dev *p=fresh();
        switch(i) {
        case 0:lp0->lp_grant=NULL;break;
        case 1:cmd=6;break;
        case 2:cmd=0xffff;break;
        case 3:cmd=0;break;
        case 4:status=1;break;
        case 5:faulty=1;break;
        case 6:post=1;break;
        case 7:nohold=1;break;
        case 8:lp0->lp_cfg_fma=false;break;
        case 9:p->lkpi_foreign=true;break;
        }
        assert(lkpi_pci_probe_permitted(p)<0 && !holds && !writes);
#ifdef LKPI_REVOKE_REQUIRED
        /* No provider implies refusal before even the first COMMAND read.
         * Trigger the independent pre/post FMA path explicitly. */
        assert(!reads && !lp0->lp_probe_started && !lkpi_io_read(lp0));
        if(i==4||i==5||i==6) {
            u16 w=0;
            assert(pci_read_config_word(p,4,&w)==-EIO && w==0xffff);
        }
#endif
        if(i==2 || i==3)assert(pci_enable_device(p)<0);
        if(i==4||i==5||i==6) {
            u16 w=0;status=faulty=0;
            assert(pci_read_config_word(p,4,&w)==-EIO && w==0xffff && reads==(i==6));
        }
        assert(!lkpi_pci_busmaster_quarantined(p));
        discard();
    }
    puts("PASS admission, existing MASTER, pre/post FMA, sticky sentinel, module and foreign");
#ifdef LKPI_REVOKE_REQUIRED
    /* Neither the old grant nor an injected stale phase can authorize BME. */
    for(int pending=0;pending<2;pending++) {
        struct pci_dev *p=fresh();
        assert(lkpi_pci_probe_permitted(p)==-EOPNOTSUPP);
        assert(lkpi_pci_busmaster_claim(p)==-EPERM && !holds && !writes && !reads);
        lp0->lp_probe_started=lp0->lp_driver_held=true;
        holds=1;
        assert(lkpi_pci_busmaster_claim(p)==-EOPNOTSUPP && !lp0->lp_claim_done);
        assert(lkpi_cfg_write(p,4,4,0)==-EPERM && lkpi_cfg_write(p,5,1,0)==-EPERM);
        cmd=lp0->lp_expected_command=6;
        lp0->lp_master_state=LKPI_MASTER_CLAIMED;
        lp0->lp_io=LKPI_IO_READY;
        race(p);
        if(pending) {
            lp0->lp_master_state=LKPI_MASTER_RELEASE_PENDING;
            lp0->lp_maps_closed=true;
            lp0->lp_io|=LKPI_IO_STOP;
        }
        assert(lkpi_pci_busmaster_release(p,true)==-EOPNOTSUPP);
        assert(lkpi_pci_busmaster_quarantined(p) && !close_once(lp0));
        assert(lkpi_pci_busmaster_release(p,true)==-EIO);
        assert(!reads && !writes && cmd==6 && holds==1);
        discard();
    }
    puts("PASS c893 denies stale grant, claim and release without COMMAND access");
    generic=no_grant=true;
#else
    for(int i=0;i<11;i++) {
        u16 old;
        struct pci_dev *p=fresh();
        assert(!lkpi_pci_probe_permitted(p) && holds==1);
        assert(lkpi_pci_probe_permitted(p)==-EBUSY);
        if(i==0)lost=1;
        if(i==1)post=2;
        if(i==2)cmd=6;
        if(i<3) {
            assert(lkpi_pci_busmaster_claim(p)<0);
            if(i==2) {
                assert(!writes && cmd==6 && !lkpi_pci_busmaster_quarantined(p));
                assert(lkpi_pci_busmaster_claim(p)<0 && close_once(lp0));
                discard();continue;
            }
        }
        else {
            assert(!lkpi_pci_busmaster_claim(p) && cmd==6);
            assert(lkpi_cfg_write(p,4,4,0)==-EPERM && lkpi_cfg_write(p,5,1,0)==-EPERM);
            switch(i){
            case 3:assert(lkpi_pci_busmaster_release(p,false)<0);break;
            case 4:cmd=7;assert(lkpi_pci_busmaster_release(p,true)<0);break;
            case 5:lost=1;assert(lkpi_pci_busmaster_release(p,true)<0);break;
            case 6:post=2;assert(lkpi_pci_busmaster_release(p,true)<0);break;
            case 7:status=1;break;
            case 8:lkpi_pci_teardown_block(p);break;
            case 10:
                dma_idle=false;
                assert(lkpi_pci_busmaster_release(p,true)==-EBUSY && cmd==6 && writes==1);
                assert(!close_once(lp0));
                dma_idle=true;
                break;
            case 9:
                race(p);
                assert(lkpi_pci_busmaster_owned(p) && writes==1);
                assert(!lkpi_pci_command_update(p,1,1,&old) && old==6 && cmd==7);
                assert(!lkpi_pci_command_update(p,1,0,&old) && old==7 && cmd==6);
                assert(!lkpi_pci_busmaster_release(p,true) && cmd==2);
                assert(!lkpi_pci_busmaster_release(p,true) && writes==4);
                assert(lkpi_pci_busmaster_claim(p)<0);
                assert(close_once(lp0));discard();continue;
            }
        }
        assert(lkpi_pci_busmaster_quarantined(p));
        int n=writes;
        assert(!close_once(lp0) && lkpi_pci_busmaster_release(p,true)<0);
        assert(writes==n && holds==1);
        discard();
    }
    puts("PASS claim, contenders, VGA, uncertainty, release and terminal states");
#endif
    cmd=2;holds=0;nonew=nested=1;
    assert(lkpi_pci_attach(&node,DDI_ATTACH,&drv)==-1 && list_empty(&lkpi_pci_pending));
    nonew=0;noid=1;
    assert(lkpi_pci_attach(&node,DDI_ATTACH,&drv)==-1 && nfree==1);
    noid=0;rc=-EIO;
    assert(lkpi_pci_attach(&node,DDI_ATTACH,&drv)==-1 && nfree==2 && releases==1);
    rc=1;
    assert(!lkpi_pci_attach(&node,DDI_ATTACH,&drv));
    veto=1;assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==-1 && !removals);
    veto=0;
#ifndef LKPI_TWO_PHASE
    blocked=1;
    assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==-1 && removals==1 && releases==2);
    blocked=0;
#endif
    assert(!lkpi_pci_detach(&node,DDI_DETACH,&drv));
    assert(nfree==3 && removals==1 && releases==2);
#ifdef LKPI_REVOKE_REQUIRED
    generic=no_grant=false;
    busy=1;
    assert(lkpi_pci_attach(&node,DDI_ATTACH,&drv)==DDI_FAILURE);
    assert(nfree==4 && puts_n==4 && removals==1 && releases==3);
    assert(!unmap && !holds && !reads && !writes && list_empty(&lkpi_pci_devs));
    puts("PASS reservation, generic detach, denied probe and final put");
#else
    busy=1;assert(!lkpi_pci_attach(&node,DDI_ATTACH,&drv));
    assert(!lkpi_pci_detach(&node,DDI_DETACH,&drv) && !holds && nfree==4 && cmd==2);
    assert(!lkpi_pci_attach(&node,DDI_ATTACH,&drv));lost=1;
    for(int i=0;i<2;i++)assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==-1);
    assert(nfree==4 && puts_n==4 && removals==3 && releases==3 && holds==1);
#ifdef LKPI_TWO_PHASE
    assert(!unmap && !lp0->lp_releasable);
#else
    assert(unmap==3);
#endif
    puts("PASS reservation, generic +1, detach retry, devres re-entry, final put, retained owner");
#endif
}
