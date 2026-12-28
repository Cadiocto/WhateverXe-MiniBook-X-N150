/* Host-only setup of a private PCI wrapper and its two read-only properties.
 * Grant, generation and mapping all originate from the C code under test. */
#include "lkpi_pci.c"
static struct lkpi_pdev lp;
static struct lkpi_npe_stage stage;
#ifdef TL13_JOINED_BARS
#include "adln-npe-properties.h"
static pci_regspec_t regdata[7], addr[6];
_Static_assert(sizeof (regdata) == sizeof (capture_regs), "reg cells");
_Static_assert(sizeof (addr) == sizeof (capture_assigned), "assigned cells");
#else
static pci_regspec_t regdata[3], addr[2];
#endif
static unsigned calls;
static int scenario;

int ddi_prop_lookup_int_array(dev_t dev, dev_info_t *dip, uint_t flags,
    char *name, int **data, uint_t *n)
{
    if (dip!=stage.pending.dip || flags!=DDI_PROP_DONTPASS)
        return DDI_PROP_NOT_FOUND;
    if (++calls==4 && scenario==13) addr[1].pci_phys_low+=4096;
    *data=(int *)(void *)(name[0]=='r'? regdata:addr);
    *n=(name[0]=='r'?sizeof regdata:sizeof addr)/sizeof (int);
    return DDI_PROP_SUCCESS;
}
void ddi_prop_free(void *ignored){}
void *fixture(dev_info_t *dip, int test)
{
    uint_t bdf=PCI_REG_MAKE_BDFR(0,2,0,0);
    calls=0;
    scenario=test;
#ifdef TL13_JOINED_BARS
    /* Reuse the port and three fixed aliases. The joined RAM test
     * sets its own lower addresses for both memory BARs below. */
    __builtin_memcpy(regdata, capture_regs, sizeof regdata);
    __builtin_memcpy(addr, capture_assigned, sizeof addr);
#endif
    regdata[0]=(pci_regspec_t){.pci_phys_hi=bdf};
    for (unsigned i=0;i<2;++i) {
        regdata[i+1]=(pci_regspec_t){.pci_phys_hi=bdf|PCI_ADDR_MEM64|
            (i?(PCI_PREFETCH_B|0x18):0x10),.pci_size_low=i?0x10000000:0x1000000};
        addr[i]=regdata[i+1];
        addr[i].pci_phys_hi |= PCI_RELOCAT_B;
        addr[i].pci_phys_low=i?0x20000000:0x10000000;
    }
    lp=(struct lkpi_pdev){.lp_fm_initialized=1,.lp_cfg_fma=1};
    struct pci_dev *d=&lp.lp_pdev;
    d->dev.lkpi_dip=dip;
    d->lkpi_cfg=(void*)&stage;
    d->bus=&d->lkpi_bus;
    d->devfn=0x10;
    d->vendor=0x8086; d->device=0x46d4;
    d->subsystem_vendor=0x1e50; d->subsystem_device=0x8039;
    if (test==14) lp.lp_cfg_fault=1;
    stage=(struct lkpi_npe_stage){.lp=&lp,.pending={.dip=dip}};
    return &stage;
}
int published(const void *token, uint64_t gen)
{
    struct pci_dev *d=&lp.lp_pdev;
    if (!token)
        return !lp.lp_translation && !lp.lp_grant && !lp.lp_bar_generation &&
            !d->resource[0].start && !d->resource[2].start && !stage.state;
    return stage.state==LKPI_RETAINED && lp.lp_grant==token &&
        lp.lp_grant->generation==gen && lp.lp_bar_generation==gen &&
        lp.lp_translation==&lp.lp_frozen && d->resource[0].start==0x40000000 &&
        d->resource[2].start==0x50000000 && d->resource[2].end==0x5fffffff &&
        calls==4 && lkpi_npe_accept(d->dev.lkpi_dip,&stage)!=0;
}
int advance(unsigned op, uint64_t gen)
{
    uint64_t receipt=0;
    if (op==5) {
        lp.lp_master_state=LKPI_MASTER_RELEASE_PENDING;
        lp.lp_generation=gen;
        lp.lp_owner=lp.lp_grant;
        lp.lp_claim_done=true;
    }
    if (!op || op==5) return lkpi_pci_revoke_capability(&lp);
    return lkpi_pci_owner_step(lp.lp_grant,op-1,gen,&receipt);
}
