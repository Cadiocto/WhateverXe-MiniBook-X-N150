/*
 * RAM-only LinuxKPI integration. The callback reservation, module hold,
 * DMA lists, PCI config, fences and DRM facade below represent external
 * inputs. No shadow data is written as an engine result. PCI transitions,
 * STOP, lease checks and release ordering execute the production bodies.
 */
#include "lkpi_dma.c"
extern void abort(void);
#define CHECK_ACTIVE(x) do { if (!(x)) { printf("FAIL line %d %s\n", __LINE__, #x); abort(); } } while (0)
static struct drm_device drm;
static int fails, initialized, puts_called, done, finished, locked, visits;
extern int command;
extern ddi_acc_handle_t config(void);
bool lkpi_io_pending(void *d, unsigned int refs) { CHECK_ACTIVE(!refs); return false; }
struct dev_ops *mod_hold_dev_by_devi(dev_info_t *dip)
{
    CHECK_ACTIVE(dip==stage.pending.dip);
    return (void*)&stage;
}
void pci_config_put16(ddi_acc_handle_t h,off_t off,uint16_t value)
{
    CHECK_ACTIVE(h==config() && off==4 && (value==6 || value==2) && (value^command)==4);
    if(!(fails==8 && value==2)) command=value;
}
void pci_config_put8(ddi_acc_handle_t h,off_t off,uint8_t v){abort();}
void pci_config_put32(ddi_acc_handle_t h,off_t off,uint32_t v){abort();}
void lkpi_device_fini(struct device *d) { abort(); }
void (mutex_destroy)(kmutex_t *m) { abort(); }
void ddi_fm_fini(dev_info_t *d) { abort(); }
bool lkpi_drm_is_owner(struct drm_device *d) { return d==&drm; }
int lkpi_drm_private_init(struct drm_device *d,struct drm_gem_object *o,size_t size)
{
    CHECK_ACTIVE(d==&drm && o==&stage.gem && size==12288 && !initialized &&
        o->funcs && !o->funcs->illumos_umem(o));
    if(fails==1) return -ENOMEM;
    if(fails==11) CHECK_ACTIVE(!lkpi_npe_cutoff(d,0));
    if(fails==12) stage.console=NULL;
    if(fails==13) pci_set_drvdata(&lp.lp_pdev,NULL);
    if(fails==14) drm.registered=false;
    initialized++;
    o->resv=&o->_resv;
    o->dev=d;
    o->size=size;
    kref_init(&o->refcount);
    return 0;
}
bool dma_resv_trylock(struct dma_resv *r)
{
    CHECK_ACTIVE(!locked && initialized && r==stage.gem.resv);
    if (fails==2) return false;
    locked++;
    return true;
}
bool dma_resv_test_signaled(struct dma_resv *r,enum dma_resv_usage usage)
{
    CHECK_ACTIVE(locked && r==stage.gem.resv && usage==DMA_RESV_USAGE_BOOKKEEP);
    return fails!=3;
}
void lkpi_dma_resv_unlock(struct dma_resv *r)
{
    CHECK_ACTIVE(locked && r==stage.gem.resv);
    locked--;
    /* Simulate changes after fence inspection, before the final put. */
    if(fails==22) stage.console=NULL;
    if(fails==23) lp.lp_drain_done=0;
    if(fails==24) command=6;
    if(fails==25) stage.gem.handle_count++;
    if(fails==26) drm.unplugged=false;
}
void drm_gem_object_put(struct drm_gem_object *o)
{
    CHECK_ACTIVE(!puts_called++ && o==&stage.gem && !locked && command==2);
    if (fails!=4) o->funcs->free(o);
}
int drm_illumos_gem_private_ready(struct drm_gem_object *o)
{
    CHECK_ACTIVE(puts_called==1 && o==&stage.gem && stage.last && !finished);
    return fails==5 ? -EBUSY : 0;
}
int drm_illumos_gem_private_finish(struct drm_gem_object *o)
{
    CHECK_ACTIVE(puts_called==1 && o==&stage.gem && !finished++);
    /* The Rust worker is finished. The data lease still belongs to Gate. */
    if(fails==27) lp.lp_idle_done=0;
    if(fails==28) stage.console=NULL;
    if(fails==29) command=6;
    if(fails==30) lp.lp_pdev.irq=17;
    if(fails==31) drm.registered=false;
    if(fails==32) stage.submit_gate=1;
    return fails==6 ? -EIO : 0;
}
void lkpi_drm_private_done(struct drm_device *d)
{
    CHECK_ACTIVE(initialized && d==&drm && finished && !stage.bus && !done++);
}
static int visit(void *arg, struct dma_resv *r, uint64_t bus, size_t count)
{
    CHECK_ACTIVE(arg==&drm && initialized && !visits++ && bus==0x200000 &&
        count==12288 && r==stage.gem.resv && command==6);
    return fails==7 ? EIO : 0;
}
int run_active(uint32_t *words, int which)
{
    struct pci_dev *d=&lp.lp_pdev;
    int err;
    fails=which;
    initialized=puts_called=done=finished=locked=visits=0;
    CHECK_ACTIVE(command==2 && !lkpi_npe_data_alloc(&stage,words,3072));
    lkpi_dma_ready=true;
    INIT_LIST_HEAD(&lkpi_dma_leases);
    d->dev.release=lkpi_pci_dev_release;
    d->dev.bus=&pci_bus_type;
    d->lkpi_cfg=config();
    d->cfg_size=256;
    drm.dev=&d->dev;
    /* Set up the PCI callback reservation, not the result of CLAIM. */
    lp.lp_busy_thread=lp.lp_cmd_thread=curthread;
    lp.lp_probe_active=true;
    CHECK_ACTIVE(lkpi_npe_gem_visit(&stage,&drm,visit,&drm) && !visits);
    CHECK_ACTIVE(!lkpi_pci_probe_permitted(d) && !lkpi_pci_busmaster_claim(d));
    CHECK_ACTIVE(command==6);
    err=lkpi_npe_gem_visit(&stage,&drm,visit,&drm);
    CHECK_ACTIVE((err!=0)==(fails==1 || fails==7));
    CHECK_ACTIVE(visits==(fails!=1));
    CHECK_ACTIVE(lkpi_npe_gem_visit(&stage,&drm,visit,&drm));
    CHECK_ACTIVE(lkpi_npe_gem_collect(&stage,&drm,words,3072) && !puts_called);
    lp.lp_probe_active=false;
    if(fails==9) command=2;
    err=lkpi_pci_stop_begin(d);
    if(fails==9 || fails==10) {
        CHECK_ACTIVE(err && !puts_called && lkpi_npe_gem_collect(&stage,&drm,words,3072));
        return -1;
    }
    CHECK_ACTIVE(!err && command==6);
    err=lkpi_pci_busmaster_release(d,true);
    if(fails==8) {
        CHECK_ACTIVE(err && !puts_called && lkpi_npe_gem_collect(&stage,&drm,words,3072));
        return -1;
    }
    CHECK_ACTIVE(!err && command==2);
    err=lkpi_npe_gem_collect(&stage,&drm,words,3072);
    if (fails==2 || fails==3) {
        CHECK_ACTIVE(err==EBUSY && !puts_called);
        fails=0;
        err=lkpi_npe_gem_collect(&stage,&drm,words,3072);
    }
    CHECK_ACTIVE(lkpi_npe_gem_collect(&stage,&drm,words,3072));
    if (fails>=4 && fails<=6) {
        CHECK_ACTIVE(err && !done && puts_called==1 && stage.state==LKPI_HELD);
        return -1;
    }
    CHECK_ACTIVE(!err && done==(fails!=1) && stage.state==LKPI_SPENT);
    return 0;
}
void lkpi_dev_printk(const char *level, const struct device *dev, const char *fmt,...) { }
