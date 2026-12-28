/*
 * RAM-only module loader and driver callback. The callback uses the
 * production admission service. Cases 79 and 80 cancel before BEGIN.
 * Cases 81-84 also join the CHECK-3 session to LinuxKPI shutdown.
 */
static int fault, holds, releases, called, removed;
enum { NO_BEGIN_ACTIVE = 79, NO_BEGIN_GEM = 80 };
extern int cancel_without_begin(struct drm_device *);
/* Report this boundary in the paired Gate errno namespace. */
int joined_gt_timeout(void) { return -ETIMEDOUT; }
static uint64_t token;
static struct dev_ops *installed_ops = (void*)&token;
static struct pci_device_id ids[] = {
    { .vendor=0x8086,.device=0x46d4,.subvendor=PCI_ANY_ID,
      .subdevice=PCI_ANY_ID,.driver_data=1234 }, {0} };
major_t ddi_name_to_major(const char *s)
{
    CHECK_ACTIVE(!strcmp(s,"i915n"));
    return fault==1 ? (major_t)-1 : 7;
}
struct dev_ops *mod_hold_dev_by_major(major_t major)
{
    CHECK_ACTIVE(major==7 && !holds);
    if(fault==2) return NULL;
    ++holds;
    return fault==3 ? (void*)&holds : installed_ops;
}
void mod_rele_dev_by_major(major_t major)
{
    CHECK_ACTIVE(major==7 && holds==1 && !called);
    holds--;
    releases++;
}
static const struct i915n_check3_owner *const control =
    (const struct i915n_check3_owner *)&token;
static int driver_probe(struct pci_dev *d, const struct pci_device_id *ent)
{
    CHECK_ACTIVE(ent==ids && d==&lp.lp_pdev && !called++ && holds==1);
    CHECK_ACTIVE(stage.ops==installed_ops && stage.major==7 && lp.lp_probe_active);
    CHECK_ACTIVE(lkpi_pci_private_drm(&d->dev)<0 && !lkpi_pci_probe_permitted(d));
    CHECK_ACTIVE(lkpi_pci_private_drm(&d->dev)==1);
    CHECK_ACTIVE(!lkpi_pci_dev_of(stage.pending.dip));
    CHECK_ACTIVE(!lkpi_npe_preflight(&stage));
    CHECK_ACTIVE(lkpi_npe_data_discard(&stage,(void*)&token,3072));
    lkpi_npe_unbind(installed_ops,d->driver);
    pci_unregister_driver(d->driver);
    CHECK_ACTIVE(lkpi_i915_table==d->driver && lkpi_i915_unique(d->driver));
    if(fault>=12) {
        CHECK_ACTIVE(lkpi_pci_busmaster_claim(d) && !lp.lp_claim_done && command==2);
        drm=(struct drm_device){.dev=&d->dev};
        CHECK_ACTIVE(lkpi_pci_publish_private(&drm));
        drm.registered=true;
        drm.primary=(void*)&token;
        CHECK_ACTIVE(lkpi_pci_publish_private(&drm));
        drm.primary=NULL;
        CHECK_ACTIVE(!lkpi_pci_publish_private(&drm));
        CHECK_ACTIVE(lkpi_pci_publish_private(&drm));
        CHECK_ACTIVE(lkpi_pci_busmaster_claim(d) && !lp.lp_claim_done);
        uint64_t epoch=1;
        CHECK_ACTIVE(lkpi_npe_probe_epoch(&drm,false,&epoch)<0 && !epoch);
        pci_set_drvdata(d,&drm);
        CHECK_ACTIVE(!lkpi_npe_probe_epoch(&drm,false,&epoch) && epoch==stage.gen);
        CHECK_ACTIVE(lkpi_npe_probe_epoch(&drm,true,&epoch)<0 && !epoch);
        CHECK_ACTIVE(!lkpi_npe_probe_owner(&drm,false,stage.gen+1,false));
        CHECK_ACTIVE(!lkpi_npe_probe_owner(&drm,true,stage.gen,false));
        CHECK_ACTIVE(lkpi_npe_probe_owner(&drm,false,stage.gen,false)==(fault==12 ? NULL : control));
        CHECK_ACTIVE(!lkpi_pci_busmaster_claim(d) && command==6);
        CHECK_ACTIVE(!lkpi_npe_probe_owner(&drm,false,stage.gen,false));
        CHECK_ACTIVE(!lkpi_npe_probe_owner(&drm,true,stage.gen+1,false));
        CHECK_ACTIVE(!lkpi_npe_probe_owner(&drm,true,stage.gen,true));
        CHECK_ACTIVE(lkpi_npe_probe_owner(&drm,true,stage.gen,false)==(fault==12 ? NULL : control));
        CHECK_ACTIVE(!stage.check3_claimed);
        if (fault!=76)
            CHECK_ACTIVE(lkpi_npe_probe_owner(&drm,true,stage.gen,true)==(fault==12 ? NULL : control));
        if (fault!=76)
            CHECK_ACTIVE(!lkpi_npe_probe_owner(&drm,true,stage.gen,true));
        if (fault>=73 && fault<NO_BEGIN_ACTIVE) {
            switch(fault) {
            case 73: stage.check3=NULL; break;
            case 74: stage.check3_epoch++; break;
            case 75: stage.check3_console=&token; break;
            case 76: CHECK_ACTIVE(stage.check3_validated && !stage.check3_claimed); break;
            case 77: stage.check3_seen=NULL; break;
            case 78: stage.submit_gate=2; break;
            }
            return 0;
        }
        CHECK_ACTIVE(lkpi_npe_probe_epoch(&drm,false,&epoch)<0 && !epoch);
        CHECK_ACTIVE(!lkpi_npe_probe_epoch(&drm,true,&epoch) && epoch==stage.gen);
        drm.render=(void*)&token;
        CHECK_ACTIVE(lkpi_npe_probe_epoch(&drm,true,&epoch)<0 && !epoch);
        drm.render=NULL;
        lp.lp_bar_generation++;
        CHECK_ACTIVE(lkpi_npe_probe_epoch(&drm,true,&epoch)<0 && !epoch);
        lp.lp_bar_generation--;
        CHECK_ACTIVE(!lkpi_npe_probe_epoch(&drm,true,&epoch) && epoch==stage.gen);
        return 0;
    }
    if(fault==8) command=6;
    if(fault==9) stage.console=NULL;
    if(fault==10) return 0;
    return -ENODEV;
}
extern uintptr_t test_backing(void);
static int mismatch;
static void current_gem(int expected)
{
    struct drm_gem_object *obj=(void*)&token;
    struct dma_resv *resv=(void*)&token;
    uint64_t addr=1, gen=2;
    size_t size=3;
    uint64_t pa[3]={0x600000,0x911000,0xc22000};
    if (mismatch && mismatch <= 3) pa[mismatch-1]+=4096;
    int err=lkpi_npe_gem_current(&drm,&obj,&resv,&addr,&size,&gen,
        test_backing()+(mismatch==4 ? 4096 : 0),mismatch==5 ? NULL : pa);
    if(expected)
        CHECK_ACTIVE(!err && obj==&stage.gem && resv==&stage.gem._resv &&
            addr==0x200000 && size==12288 && gen && gen==stage.gen);
    else
        CHECK_ACTIVE(err && !obj && !resv && !addr && !size && !gen);
}
static int consume(void *arg, struct dma_resv *r, uint64_t bus, size_t count)
{
    CHECK_ACTIVE(lkpi_npe_submit(&stage,stage.pending.dip,visit,arg)==EBUSY);
    CHECK_ACTIVE(lkpi_npe_shutdown(&stage,stage.pending.dip,(void*)&token,3072)==EBUSY);
    uint64_t idle=1,drain=2;
    CHECK_ACTIVE(lkpi_npe_quiesce(&drm,stage.gen,&idle,&drain)==-EPERM &&
        !idle && !drain && !lkpi_pci_io_closed(&lp.lp_pdev));
    CHECK_ACTIVE(holds==1 && !removed && !releases);
    current_gem(1);
    for (mismatch=1; mismatch<=5; ++mismatch) current_gem(0);
    mismatch=0;
    stage.bus+=4096; current_gem(0); stage.bus-=4096;
    stage.gen++; current_gem(0); stage.gen--;
    lp.lp_busy_thread=NULL; current_gem(0); lp.lp_busy_thread=curthread;
    lp.lp_cmd_thread=NULL; current_gem(0); lp.lp_cmd_thread=curthread;
    stage.removing=true; current_gem(0); stage.removing=false;
    stage.submit_gate=3; current_gem(0); stage.submit_gate=1;
    stage.gem.resv=NULL; current_gem(0); stage.gem.resv=r;
    stage.gem.size-=4096; current_gem(0); stage.gem.size+=4096;
    stage.gem.handle_count++; current_gem(0); stage.gem.handle_count--;
    drm.registered=false; current_gem(0); drm.registered=true;
    current_gem(1);
    if (fault>=END_REMOVE)
        start_end_case(&drm,&lp.lp_pdev,stage.gen,fault);
    int ret=visit(arg,r,bus,count);
    if(fault==53) CHECK_ACTIVE(!lkpi_npe_cutoff(&drm,0));
    if(fault==54) drm.registered=false;
    if(fault==55) stage.bus+=4096;
    return ret;
}
static void driver_remove(struct pci_dev *d)
{
    int err;
    CHECK_ACTIVE(fault>=12 && holds==1 && removed++ <= ((fault==40 || fault==46)) && command==6);
    CHECK_ACTIVE(lp.lp_cmd_thread==curthread && lp.lp_busy_thread==curthread);
    CHECK_ACTIVE(!lp.lp_probe_active && pci_get_drvdata(d)==&drm);
    CHECK_ACTIVE(lkpi_npe_shutdown(&stage,stage.pending.dip,(void*)&token,3072)==EBUSY);
    int old_visits=visits;
    CHECK_ACTIVE(lkpi_npe_gem_visit(&stage,&drm,visit,&drm) && old_visits==visits);
    if (fault==NO_BEGIN_ACTIVE || fault==NO_BEGIN_GEM) {
        CHECK_ACTIVE(stage.removing && !lp.lp_idle_done && !lp.lp_drain_done);
        CHECK_ACTIVE(stage.state==(fault==NO_BEGIN_GEM ? LKPI_GEM : LKPI_ACTIVE));
        err=cancel_without_begin(&drm);
        CHECK_ACTIVE(err==-EIO && stage.submit_gate==(fault==NO_BEGIN_GEM ? 3 : 2) && !lkpi_pci_io_closed(d));
        lkpi_npe_remove_result(&drm,err);
        return;
    }
    if (fault>=END_REMOVE) {
        CHECK_ACTIVE(stage.removing && stage.state==LKPI_GEM && stage.submit_gate==3);
        CHECK_ACTIVE(stage.drm==&drm && !lp.lp_idle_done && !lp.lp_drain_done);
        err=retry_end_in_remove(&drm,d,stage.gen);
        CHECK_ACTIVE(!puts_called && !finished && !done);
        if (!err) {
            CHECK_ACTIVE(fault==END_REMOVE && command==2 && lkpi_npe_unbinding(&drm,stage.gen));
            drm.unplugged=true;
        }
        lkpi_npe_remove_result(&drm,err);
        if (!err) pci_set_drvdata(d,NULL);
        return;
    }
    if(fault==48) {
        err=lkpi_npe_cutoff(&drm,stage.gen+1);
        CHECK_ACTIVE(err==-EIO && !lkpi_pci_io_closed(d));
        lkpi_npe_remove_result(&drm,err);
        return;
    }
    if(fault==19) return;
    if((fault==40 || fault==46) && removed==1) {
        lkpi_npe_remove_result(&drm,-EBUSY);
        return;
    }
    if(fault==41) {
        lkpi_npe_remove_result(&drm,-ETIMEDOUT);
        return;
    }
    uint64_t idle=1, drain=2;
    CHECK_ACTIVE(!lkpi_npe_unbinding(&drm,stage.gen));
    CHECK_ACTIVE(stage.removing && lkpi_npe_quiesce(&drm,stage.gen,&idle,&idle)==-EINVAL);
    CHECK_ACTIVE(lkpi_npe_quiesce(&drm,stage.gen+1,&idle,&drain)==-EPERM && !idle && !drain);
    if(fault==32) lp.lp_idle_done=stage.gen;
    if(fault==33) lp.lp_drain_done=stage.gen;
    if(fault==34) stage.removing=false;
    if(fault==35) drm.registered=false;
    if(fault==36) lp.lp_maps_closed=true;
    if(fault==37) lp.lp_bar_generation++;
    if(fault==38) stage.gen++;
    if(fault==39) lp.lp_probe_active=true;
    err=lkpi_npe_quiesce(&drm,stage.gen,&idle,&drain);
    if(fault==20 || fault==21 || (fault>=32 && fault<=39)) {
        CHECK_ACTIVE(err && !idle && !drain);
        return;
    }
    CHECK_ACTIVE(!err && command==2 && idle==stage.gen && drain==stage.gen);
    CHECK_ACTIVE(lkpi_npe_unbinding(&drm,stage.gen));
    CHECK_ACTIVE(!lkpi_npe_unbinding(&drm,stage.gen+1));
    lp.lp_busy_thread=NULL;
    CHECK_ACTIVE(!lkpi_npe_unbinding(&drm,stage.gen));
    lp.lp_busy_thread=curthread;
    lp.lp_drain_done=0;
    CHECK_ACTIVE(!lkpi_npe_unbinding(&drm,stage.gen));
    lp.lp_drain_done=stage.gen;
    CHECK_ACTIVE(lkpi_npe_unbinding(&drm,stage.gen));
    CHECK_ACTIVE(lkpi_npe_quiesce(&drm,stage.gen,&idle,&drain)==-EPERM && !idle && !drain);
    drm.unplugged=true;
    if(fault!=42)
        lkpi_npe_remove_result(&drm,fault==44 ? -EBUSY : fault==45 ? EINVAL : 0);
    if(fault==43) lkpi_npe_remove_result(&drm,0);
    if(fault==22) return;
    pci_set_drvdata(d,NULL);
    if(fault==23) d->lkpi_irq=(void*)&token;
    if(fault==24) stage.console=NULL;
    if(fault==29) d->msix_enabled=true;
    if(fault==30) d->msi_enabled=true;
    if(fault==31) lp.lp_map_users++;
    /* Mutation between the last in-driver check and the PCI callback return. */
    if(fault==56) lp.lp_idle_done=0;
    if(fault==57) lp.lp_drain_done++;
    if(fault==58) d->irq=17;
    if(fault==59) stage.submit_gate=1;
    if(fault==60) drm.unplugged=false;
    if(fault==61) drm.registered=false;
}
static int run_service(dev_info_t *dip, uint32_t *words)
{
    struct pci_dev *d=&lp.lp_pdev;
    int err;
    CHECK_ACTIVE(stage.state==LKPI_ACTIVE && command==6 && holds==1);
    if (fault>=END_REMOVE)
        CHECK_ACTIVE(!lkpi_npe_receipt_v1(&stage,stage.console,N150_OPEN,41,NULL,0));
    CHECK_ACTIVE(lkpi_npe_probe(&stage,dip,words,3072,&err) && stage.state==LKPI_ACTIVE);
    CHECK_ACTIVE(lkpi_npe_data_discard(&stage,words,3072) && stage.state==LKPI_ACTIVE);
    CHECK_ACTIVE(lkpi_npe_submit(&stage,(void*)&token,visit,&drm) && !visits);
    CHECK_ACTIVE(lkpi_npe_shutdown(&stage,dip,words,3071) && !removed);
    if(fault!=13 && fault!=46 && fault!=47 && fault!=NO_BEGIN_ACTIVE) {
        current_gem(0);
        err=lkpi_npe_submit(&stage,dip,consume,&drm);
        current_gem(0);
        if(fault==54 || fault==55) {
            CHECK_ACTIVE(err && visits==1 && lkpi_pci_io_closed(d) && !done && !puts_called);
            return -1;
        }
        if(fault==53) CHECK_ACTIVE(err && !lkpi_pci_io_closed(d) && visits==1);
        if(fault>=50 && fault<=52) {
            CHECK_ACTIVE(err && !visits && lkpi_pci_io_closed(d) && !done && !puts_called);
            return -1;
        }
        CHECK_ACTIVE((err!=0)==(fault==16 || fault==17 || fault==49 || fault==53));
        CHECK_ACTIVE(visits==(fault!=16 && fault!=49) && command==6 && !lp.lp_cmd_thread);
        CHECK_ACTIVE(lkpi_npe_submit(&stage,dip,visit,&drm) && !removed);
    }
    if (fault>=END_REMOVE) {
        CHECK_ACTIVE(stage.state==LKPI_GEM && stage.submit_gate==1 && stage.visited);
        CHECK_ACTIVE(!lp.lp_busy_thread && !lp.lp_cmd_thread && !stage.removing);
        CHECK_ACTIVE(end_before_remove(&drm,stage.gen)==-EBUSY);
        CHECK_ACTIVE(stage.submit_gate==3 && !stage.reported && !removed && command==6);
        CHECK_ACTIVE(!lp.lp_idle_done && !lp.lp_drain_done && !lkpi_pci_io_closed(d));
        CHECK_ACTIVE(lkpi_npe_submit(&stage,dip,visit,&drm)==EBUSY && visits==1);
        CHECK_ACTIVE(lkpi_npe_gem_collect(&stage,&drm,words,3072)==EBUSY);
        CHECK_ACTIVE(!puts_called && !finished && !done && holds==1 && !releases &&
            stage.bus==0x200000 && kref_read(&stage.gem.refcount)==1);
    }
    if(fault==47) {
        CHECK_ACTIVE(!lkpi_npe_cutoff(&drm,0) && !stage.visited && !stage.reported);
        CHECK_ACTIVE(lkpi_npe_submit(&stage,dip,visit,&drm)==EBUSY && !visits);
        CHECK_ACTIVE(!lkpi_pci_io_closed(d));
    }
    if(fault==25) command=2;
    if(fault==26) pci_set_drvdata(d,&token);
    if(fault==27) stage.console=NULL;
    err=lkpi_npe_shutdown(&stage,dip,words,3072);
    if((fault==40 || fault==46)) {
        if(fault==46) CHECK_ACTIVE(!stage.visited && !visits);
        CHECK_ACTIVE(err==EBUSY && stage.reported && !stage.removing && !lp.lp_removed);
        CHECK_ACTIVE(!lkpi_pci_io_closed(d) && !puts_called && command==6);
        CHECK_ACTIVE(lkpi_npe_submit(&stage,dip,visit,&drm)==EBUSY);
        err=lkpi_npe_shutdown(&stage,dip,words,3072);
    }
    if(fault==41) CHECK_ACTIVE(err==ETIMEDOUT);
    if(fault==48) CHECK_ACTIVE(err==EIO && removed==1);
    if(fault>=42 && fault<=45) CHECK_ACTIVE(err==EIO && lp.lp_removed && !puts_called);
    if(fault==14 || fault==15) {
        CHECK_ACTIVE(err==EBUSY && !puts_called && removed==1 && command==2);
        fails=0;
        err=lkpi_npe_shutdown(&stage,dip,words,3072);
    }
    CHECK_ACTIVE(holds==1 && !releases && !lp.lp_busy_thread && !lp.lp_cmd_thread);
    CHECK_ACTIVE(lkpi_npe_shutdown(&stage,dip,words,3072));
    CHECK_ACTIVE(removed==((fault==40 || fault==46) ? 2 : !(fault>=25 && fault<=27)));
    if (fault==NO_BEGIN_ACTIVE || fault==NO_BEGIN_GEM) {
        CHECK_ACTIVE(err==EIO && stage.state==LKPI_HELD && stage.reported &&
            stage.remove_error==EIO && lp.lp_removed && removed==1);
        CHECK_ACTIVE(lkpi_pci_io_closed(d) && stage.submit_gate==(fault==NO_BEGIN_GEM ? 3 : 2) &&
            !lp.lp_idle_done && !lp.lp_drain_done && command==6);
        CHECK_ACTIVE(lkpi_npe_submit(&stage,dip,visit,&drm)==EBUSY);
        CHECK_ACTIVE(lkpi_npe_shutdown(&stage,dip,words,3072)==EBUSY);
        CHECK_ACTIVE(lkpi_npe_data_discard(&stage,words,3072));
        CHECK_ACTIVE(lkpi_npe_gem_collect(&stage,&drm,words,3072));
        CHECK_ACTIVE(stage.state==LKPI_HELD && stage.bus==0x200000 &&
            pci_get_drvdata(d)==&drm && holds==1 && !releases && removed==1);
        CHECK_ACTIVE(initialized==(fault==NO_BEGIN_GEM) && visits==initialized &&
            !puts_called && !finished && !done && !locked);
        if (initialized)
            CHECK_ACTIVE(stage.gem.resv==&stage.gem._resv && kref_read(&stage.gem.refcount)==1);
        return -1;
    }
    if (fault>=END_REMOVE) {
        CHECK_ACTIVE(removed==1 && lp.lp_removed && stage.reported && visits==1);
        receive_after_remove(&stage,stage.console,err);
        CHECK_ACTIVE(lkpi_npe_submit(&stage,dip,visit,&drm)==EBUSY);
        if (fault==END_REMOVE) {
            CHECK_ACTIVE(!err && stage.state==LKPI_SPENT && !stage.remove_error);
            CHECK_ACTIVE(puts_called==1 && finished==1 && done==1 && !stage.bus);
            CHECK_ACTIVE(command==2 && !pci_get_drvdata(d));
            return 0;
        }
        CHECK_ACTIVE(err==(fault==END_GT_TIMEOUT ? ETIMEDOUT : EIO));
        CHECK_ACTIVE(stage.state==LKPI_HELD && stage.remove_error==err && lkpi_pci_io_closed(d));
        CHECK_ACTIVE(!done && !puts_called && !finished && stage.bus==0x200000 &&
            kref_read(&stage.gem.refcount)==1 && pci_get_drvdata(d)==&drm);
        CHECK_ACTIVE(command==(fault==END_TLB_LOST ? 2 : 6));
        CHECK_ACTIVE(lkpi_npe_data_discard(&stage,words,3072) && !releases);
        return -1;
    }
    if(fault>=56) {
        CHECK_ACTIVE(err==EIO && stage.state==LKPI_HELD && !done &&
            lkpi_pci_io_closed(d) && puts_called==(fault>=67) &&
            finished==(fault>=67) && removed==1);
        return -1;
    }
    if((fault>=19 && fault!=40 && fault<=45) || fault==48) {
        CHECK_ACTIVE(err && !done && lkpi_pci_io_closed(d));
        return -1;
    }
    CHECK_ACTIVE(!err && stage.state==LKPI_SPENT && command==2);
    CHECK_ACTIVE(done==(fault!=13 && fault!=16 && fault!=46 && fault!=47));
    return 0;
}
static struct pci_driver table = {
    .name="i915",.probe=driver_probe,.remove=driver_remove,.id_table=ids };
int run_probe(uint32_t *words, int which)
{
    int ret,cleanup;
    struct pci_dev *d=&lp.lp_pdev;
    struct pci_driver duplicate=table;
    void *original=ddi_get_driver_private(stage.pending.dip);

    fault=which;
    holds=releases=called=removed=0;
    initialized=puts_called=done=finished=locked=visits=0;
    fails=which>=NO_BEGIN_ACTIVE ? 0 : which==14 ? 2 : which==15 ? 3 : which==16 ? 1 :
        which>=56 ? which-40 : which>=50 ? which-38 : which==49 ? 11 : which==17 ? 7 : which==21 ? 8 : which==28 ? 4 : 0;
    lkpi_dma_ready=true;
    INIT_LIST_HEAD(&lkpi_dma_leases);
    /* Reset the loader only between independent RAM boots. */
    lkpi_i915_ops=NULL;
    lkpi_i915_table=NULL;
    lkpi_i915_reserved=NULL;
    __builtin_memset(lkpi_pci_drivers,0,sizeof lkpi_pci_drivers);
    INIT_LIST_HEAD(&lkpi_pci_pending);
    INIT_LIST_HEAD(&lkpi_pci_devs);
    INIT_LIST_HEAD(&lkpi_pci_foreign);
    if(fault!=4) list_add_tail(&stage.pending.link,&lkpi_pci_pending);
    stage.console=original;
    d->dev.release=lkpi_pci_dev_release;
    d->dev.bus=&pci_bus_type;
    d->lkpi_cfg=config();
    d->cfg_size=256;
    d->class=0x30000;
    CHECK_ACTIVE(original && !pci_register_driver(&table));
    CHECK_ACTIVE(!lkpi_npe_bind(installed_ops,&table));
    CHECK_ACTIVE(lkpi_npe_bind(installed_ops,&table));
    if(fault==5) CHECK_ACTIVE(!pci_register_driver(&duplicate));
    ids[0].device=fault==6 ? 0x1234 : 0x46d4;
    if(fault==7) stage.console=&token;
    CHECK_ACTIVE(!lkpi_npe_data_alloc(&stage,words,3072));
    if (fault<=12) {
        ret=lkpi_npe_probe(&stage,stage.pending.dip,words,3072,&cleanup);
    } else {
        CHECK_ACTIVE(lkpi_npe_probe_check3(&stage,stage.pending.dip,NULL,control,words,3072,&cleanup)==EINVAL);
        CHECK_ACTIVE(lkpi_npe_probe_check3(&stage,stage.pending.dip,original,NULL,words,3072,&cleanup)==EINVAL);
        CHECK_ACTIVE(lkpi_npe_probe_check3(&stage,stage.pending.dip,&token,control,words,3072,&cleanup)==EPERM);
        CHECK_ACTIVE(!holds && !called && stage.state==LKPI_DATA && cleanup==EBUSY);
        ret=lkpi_npe_probe_check3(&stage,stage.pending.dip,original,control,words,3072,&cleanup);
        CHECK_ACTIVE(!stage.check3 && !stage.check3_seen && !stage.check3_console);
        CHECK_ACTIVE(!lkpi_npe_probe_owner(&drm,true,stage.gen,false));
        CHECK_ACTIVE(lkpi_npe_probe_check3(&stage,stage.pending.dip,original,control,words,3072,&cleanup));
        if (fault>=73 && fault<NO_BEGIN_ACTIVE) {
            CHECK_ACTIVE(ret==EIO && stage.state==LKPI_HELD && holds==1 &&
                !releases && lkpi_pci_io_closed(d) && !lp.lp_busy_thread && !lp.lp_cmd_thread);
            return -1;
        }
    }
    CHECK_ACTIVE(ddi_get_driver_private(stage.pending.dip)==original);
    CHECK_ACTIVE(!lp.lp_busy_thread && !lp.lp_cmd_thread && !lp.lp_probe_active);
    CHECK_ACTIVE(!lkpi_pci_dev_of(stage.pending.dip) && list_empty(&lkpi_pci_devs));
    if(fault>=1 && fault<=7) {
        CHECK_ACTIVE(ret==ENODEV && cleanup && !called && !holds &&
            releases==(fault>=3) && stage.state==LKPI_DATA && !lp.lp_stage);
        CHECK_ACTIVE(!lkpi_npe_data_discard(&stage,words,3072));
        return 0;
    }
    CHECK_ACTIVE(called==1 && holds==1 && !releases &&
        lkpi_i915_reserved==&stage && lp.lp_stage==&stage);
    if (fault>=12) {
        CHECK_ACTIVE(!ret && cleanup==EBUSY);
        return run_service(stage.pending.dip,words);
    }
    CHECK_ACTIVE(ret==(fault==10 ? EIO : ENODEV));
    if(fault>=8) {
        CHECK_ACTIVE(cleanup && stage.state==LKPI_HELD);
        return -1;
    }
    CHECK_ACTIVE(!cleanup && stage.state==LKPI_SPENT);
    CHECK_ACTIVE(lkpi_npe_probe(&stage,stage.pending.dip,words,3072,&cleanup));
    return 0;
}
