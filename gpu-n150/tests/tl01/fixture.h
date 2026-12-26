static struct pci_driver drv;
static struct pci_device_id fixture_id;
static struct lkpi_pdev *lp0;
static int node, status, faulty, post, lost, holds, reads, writes, puts_n, unmap, releases;
static int nohold, noid, nonew, blocked, busy, nested, veto, rc, removals, nfree, nofm;
static u16 cmd;
static struct lkpi_pci_grant grant={ .dip=&node, .command=2 };
void lkpi_pci_memory_fault(struct pci_dev *);
int lkpi_pci_attach(dev_info_t *,ddi_attach_cmd_t,struct pci_driver *);
int lkpi_pci_detach(dev_info_t *,ddi_detach_cmd_t,struct pci_driver *);
static void lkpi_pci_free(struct lkpi_pdev *);
#ifdef LKPI_TWO_PHASE
static bool lkpi_pci_draining, generic, no_grant;
static void lkpi_pci_dev_release(struct device *);
bool lkpi_pci_devres_begin(struct device *, bool);
struct drm_device;
#endif
static struct lkpi_pdev *lkpi_pci_new(dev_info_t *d,bool foreign) {
    if (nested) {
        nested=0;
        assert(lkpi_pci_attach(d,DDI_ATTACH,&drv)==DDI_FAILURE);
    }
    if (nonew) return NULL;
    struct lkpi_pdev *l=calloc(1,sizeof(*l));
    assert(l && !pthread_mutex_init(&l->lp_cmd_lock,NULL));
#ifdef LKPI_TWO_PHASE
    l->lp_pdev.dev.lkpi_refs=1;
    l->lp_pdev.dev.release=lkpi_pci_dev_release;
#else
    assert(!pthread_mutex_init(&l->lp_lock,NULL));
#endif
    l->lp_pdev.dev.lkpi_dip=d; l->lp_pdev.lkpi_cfg=&node; l->lp_pdev.cfg_size=256;
    l->lp_cfg_fma=l->lp_fm_initialized=!nofm;
    l->lp_grant=&grant;
#ifdef LKPI_TWO_PHASE
    if(no_grant) l->lp_grant=NULL;
#endif
    lp0=l;
    return l;
}
static void put_device(struct device *d) { ++puts_n; lkpi_pci_free(container_of(d,struct lkpi_pdev,lp_pdev.dev)); }
static void *mod_hold_dev_by_devi(dev_info_t *d) { if(nohold)return NULL; holds++;return d; }
static void mod_rele_dev_by_devi(dev_info_t *d) { assert(holds>0);holds--; }
static int ddi_check_acc_handle(void *h) { return faulty; }
static void ddi_fm_acc_err_get(void *h,ddi_fm_error_t *e,int ver) { e->fme_status=status; }
static u32 getcfg(void) { ++reads; if(post==1)status=1;return cmd; }
static void putcfg(u32 value) { ++writes; if(!lost)cmd=value; if(post==2)faulty=1; }
#define pci_config_get8(h,w) getcfg()
#define pci_config_get16(h,w) getcfg()
#define pci_config_get32(h,w) getcfg()
#define pci_config_put8(h,w,v) putcfg(v)
#define pci_config_put16(h,w,v) putcfg(v)
#define pci_config_put32(h,w,v) putcfg(v)
#define pci_config_teardown(h) (*(h)=NULL)
#define pci_match_id(t,p) (noid?NULL:&fixture_id)
#define ddi_set_driver_private(d,p) ((void)0)
#define ddi_fm_fini(d) assert(!lp0->lp_pdev.lkpi_cfg)
#define lkpi_device_fini(d) ((void)0)
#define kmem_free(p,s) (++nfree,free(p))
#define ndi_rele_devi(d) ((void)(d))
#define lkpi_intel_stolen(p) ((void)0)
#define pci_free_irq_vectors(p) ((void)0)
#define lkpi_pci_unmap_all(l) (++unmap)
#define lkpi_pci_uncache_all() ((void)0)
#define lkpi_drm_detach_end(d) (blocked)
#define lkpi_drm_detach_begin(d) (veto)
static void lkpi_devres_release_all(struct device *d) {
    ++releases;
    assert(lkpi_pci_detach(&node,DDI_DETACH,&drv)==DDI_FAILURE);
}
#ifdef LKPI_TWO_PHASE
/* This fixture exercises a PCI device without any child DRM instance. */
static bool lkpi_drm_arm(struct device *d,struct drm_device **drm) {
    assert(!*drm && d->lkpi_refs==1);
    return true;
}
static bool lkpi_drm_action_present(struct device *d,struct drm_device *drm) {
    return !drm;
}
static bool lkpi_drm_finish(struct device *d,bool had) { return !had; }
static bool lkpi_io_sealed(void *owner,struct drm_device *drm,unsigned pins) {
    return owner==lp0 && !drm && !pins;
}
static bool lkpi_devres_drain(struct device *d,bool checked) {
    assert(checked && lkpi_pci_devres_begin(d,true));
    assert(!lkpi_pci_devres_begin(d,true) && !lkpi_pci_devres_begin(d,false));
    lkpi_devres_release_all(d);
    return true;
}
#endif
