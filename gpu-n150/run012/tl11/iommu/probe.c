/*
 * RAM-only module loader and driver callback. The callback uses the
 * production admission service but does not execute i915 or Rust.
 */
static int fault, holds, releases, called;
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
    if(fault==8) command=6;
    if(fault==9) stage.console=NULL;
    if(fault==10) return 0;
    return -ENODEV;
}
static void driver_remove(struct pci_dev *d){ abort(); }
static struct pci_driver table = {
    .name="i915",.probe=driver_probe,.remove=driver_remove,.id_table=ids };
int run_probe(uint32_t *words, int which)
{
    int ret,cleanup;
    struct pci_dev *d=&lp.lp_pdev;
    struct pci_driver duplicate=table;
    void *original=ddi_get_driver_private(stage.pending.dip);

    fault=which;
    holds=releases=called=0;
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
    ret=lkpi_npe_probe(&stage,stage.pending.dip,words,3072,&cleanup);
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
    CHECK_ACTIVE(ret==(fault==10 ? EIO : ENODEV));
    if(fault>=8) {
        CHECK_ACTIVE(cleanup && stage.state==LKPI_HELD);
        return -1;
    }
    CHECK_ACTIVE(!cleanup && stage.state==LKPI_SPENT);
    CHECK_ACTIVE(lkpi_npe_probe(&stage,stage.pending.dip,words,3072,&cleanup));
    return 0;
}
