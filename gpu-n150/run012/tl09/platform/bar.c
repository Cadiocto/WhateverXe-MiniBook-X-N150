/* Host bridge. Exercise the unmodified LinuxKPI BAR decoder. Only the
 * property dictionary and the external, frozen owner input are fixtures. */
#include "lkpi_pci.c"
extern int show(const char *, ...) __asm__("printf");
extern void leave(int) __asm__("exit") __attribute__((noreturn));
#define CHECK(x) do { if (!(x)) {show("bar case %d, line %d %s\n",which,__LINE__,#x);leave(1);} } while(0)
static struct lkpi_pdev lp;
static struct lkpi_pci_grant grant;
static struct lkpi_bar_translation image;
static pci_regspec_t regdata[2], addr;
static unsigned calls;
static int which;
extern void alter_route(int);
int ddi_prop_lookup_int_array(dev_t dev, dev_info_t *dip, uint_t flags,
    char *name, int **data, uint_t *n)
{
    CHECK(dip==grant.dip && flags==DDI_PROP_DONTPASS);
    ++calls;
    if (calls==4) {
        if(which==7) lp.lp_cfg_fault=1;
        if(which==8) addr.pci_phys_low+=4096;
        if(which==9) ++grant.generation;
        if(which==10) image.cpu[0]+=4096;
        alter_route(which);
    }
    *data=(int *)(void *)(name[0]=='r'? regdata:&addr);
    *n=name[0]=='r'?10:5;
    return DDI_PROP_SUCCESS;
}
void ddi_prop_free(void *ignored){}
const void *setup_bar(dev_info_t *dip, int test, const void **bytes, size_t *len)
{
    uint_t bdf=PCI_REG_MAKE_BDFR(0,2,0,0);
    which=test;
    calls=0;
    grant=(struct lkpi_pci_grant){.dip=dip,.command=PCI_COMMAND_MEMORY,.generation=23};
    regdata[0]=(pci_regspec_t){.pci_phys_hi=bdf};
    regdata[1]=(pci_regspec_t){.pci_phys_hi=bdf|PCI_ADDR_MEM32|0x10,.pci_size_low=4096};
    addr=regdata[1];
    addr.pci_phys_hi |= PCI_RELOCAT_B;
    addr.pci_phys_low=0x100000;
    image=(struct lkpi_bar_translation){.owner=&grant,.cpu_limit=0xffffffff,.cpu={0x200000}};
    CHECK(lkpi_bar_decode(bdf,regdata,2,&addr,1,&image.image));
    lp=(struct lkpi_pdev){.lp_fm_initialized=1,.lp_cfg_fma=1};
    struct pci_dev *d=&lp.lp_pdev;
    d->dev.lkpi_dip=dip;
    d->lkpi_cfg=(void*)&grant;
    d->bus=&d->lkpi_bus;
    d->devfn=0x10;
    d->vendor=0x8086; d->device=0x46d4;
    d->subsystem_vendor=0x1e50; d->subsystem_device=0x8039;
    if (which==3) d->lkpi_foreign=true;
    if (which==4) d->subsystem_device=1;
    if (which==5) lp.lp_cfg_fma=false;
    if (which==6) grant.generation=0;
    if (which==14) image.cpu[0]++;
    if (which==15) grant.command|=PCI_COMMAND_MASTER;
    *bytes=&image; *len=sizeof(image);
#ifdef OLD
    /* Reproduce TL07's behaviour with its prospective, unverified input. */
    lp.lp_translation=&image; lp.lp_grant=&grant;
#endif
    return &grant;
}
int run_bar(void)
{
    struct pci_dev *d=&lp.lp_pdev;
    int accepted=lkpi_pci_bars(d,grant.dip);
#ifndef OLD
    if(!accepted) {
        CHECK(!lp.lp_translation && !lp.lp_grant && !lp.lp_bar_generation);
        for(unsigned i=0;i<=PCI_NUM_RESOURCES;i++)
            CHECK(!d->resource[i].start && !d->resource[i].flags);
    } else {
        CHECK(lp.lp_grant==&grant && lp.lp_bar_generation==23 && calls==4);
        CHECK(lp.lp_translation==&lp.lp_frozen && d->resource[0].start==0x200000 &&
            d->resource[0].end==0x200fff && d->lkpi_regnum[0]==1);
        CHECK(!lkpi_pci_bars(d,grant.dip) && calls==4);
        CHECK(!lkpi_pci_revoke_capability(&lp));
    }
#endif
    return accepted;
}
