#include <linux/pci.h>
#include "adln_stolen_memory.h"
#include "adln_illumos_pci_config_adapter.h"
#include <stdio.h>
#include <string.h>
static int checks, failures;
#define CHECK_EQ(label, got, want) do { int g=(got),w=(want); checks++; if(g!=w){printf("FAIL %s got=%d want=%d\n",label,g,w);failures++;}else printf("PASS %s\n",label); } while(0)
#define CHECK_U64(label, got, want) do { uint64_t g=(got),w=(want); checks++; if(g!=w){printf("FAIL %s got=0x%llx want=0x%llx\n",label,(unsigned long long)g,(unsigned long long)w);failures++;}else printf("PASS %s\n",label); } while(0)
int pci_read_config_word(const struct pci_dev *pdev, int where, u16 *value)
{
 struct pci_dev *d=(struct pci_dev *)(uintptr_t)pdev;
 if(d==NULL || value==NULL)return(-19);
 if(d->read_count<3){d->read_offsets[d->read_count]=where;d->read_widths[d->read_count]=2;}
 d->read_count++;
 if(d->fail_offset==where)return(d->fail_error);
 if(where!=ADLN_CFG_GGC)return(-22);
 *value=d->ggc;return(0);
}
int pci_read_config_dword(const struct pci_dev *pdev, int where, u32 *value)
{
 struct pci_dev *d=(struct pci_dev *)(uintptr_t)pdev;
 if(d==NULL || value==NULL)return(-19);
 if(d->read_count<3){d->read_offsets[d->read_count]=where;d->read_widths[d->read_count]=4;}
 d->read_count++;
 if(d->fail_offset==where)return(d->fail_error);
 if(where==ADLN_CFG_BSM_DW0)*value=d->bsm_dw0;
 else if(where==ADLN_CFG_BSM_DW1)*value=d->bsm_dw1;
 else return(-22);
 return(0);
}
static void init_device(struct pci_dev *d)
{
 memset(d,0,sizeof(*d));d->vendor=0x8086;d->device=0x46d4;
 d->ggc=(u16)(1u<<8);d->bsm_dw0=0x12345abcU;d->bsm_dw1=1;
}
static void test_success_and_order(void)
{
 struct pci_dev d;struct adln_range out;init_device(&d);
 CHECK_EQ("adapter decode successful",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),ADLN_OK);
 CHECK_U64("adapter preserves numeric config values",out.start,UINT64_C(0x112300000));
 CHECK_EQ("adapter performs exactly three config reads",d.read_count,3);
 CHECK_EQ("adapter GGC word first",d.read_offsets[0],ADLN_CFG_GGC);
 CHECK_EQ("adapter GGC width 16",d.read_widths[0],2);
 CHECK_EQ("adapter BSM low dword second",d.read_offsets[1],ADLN_CFG_BSM_DW0);
 CHECK_EQ("adapter BSM low width 32",d.read_widths[1],4);
 CHECK_EQ("adapter BSM high dword third",d.read_offsets[2],ADLN_CFG_BSM_DW1);
 CHECK_EQ("adapter BSM high width 32",d.read_widths[2],4);
}
static void test_failures_and_limit(void)
{
 struct pci_dev d;struct adln_range out;init_device(&d);
 CHECK_EQ("unknown physical ceiling rejected before reads",adln_illumos_pci_decode_stolen(&d,0,&out),ADLN_ERANGE);
 CHECK_EQ("unknown ceiling performs no config reads",d.read_count,0);
 CHECK_EQ("too-small physical ceiling rejected",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x100000000),&out),ADLN_ERANGE);
 CHECK_U64("limit rejection clears output",out.start,0);
 d.read_count=0;d.fail_offset=ADLN_CFG_GGC;d.fail_error=-19;
 CHECK_EQ("GGC -ENODEV accessor error preserved",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),-19);
 d.fail_offset=ADLN_CFG_BSM_DW0;d.fail_error=-22;d.read_count=0;
 CHECK_EQ("BSM DW0 -EINVAL accessor error preserved",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),-22);
 d.fail_offset=ADLN_CFG_BSM_DW1;d.fail_error=-19;d.read_count=0;
 CHECK_EQ("BSM DW1 -ENODEV accessor error preserved",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),-19);
 d.fail_offset=0;d.ggc=UINT16_MAX;
 CHECK_EQ("successful accessor with all-ones GGC fails closed",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),ADLN_EREAD);
 d.ggc=(u16)(1u<<8);d.bsm_dw0=UINT32_MAX;
 CHECK_EQ("all-ones low BSM fails closed",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),ADLN_EREAD);
 d.bsm_dw0=0x12300000U;d.bsm_dw1=UINT32_MAX;
 CHECK_EQ("all-ones high BSM fails closed",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),ADLN_EREAD);
 d.bsm_dw1=1;d.device=0x46d3;
 CHECK_EQ("wrong PCI device rejected",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),ADLN_EINVAL);
 d.device=0x46d4;d.vendor=0x1234;
 CHECK_EQ("wrong PCI vendor rejected",adln_illumos_pci_decode_stolen(&d,UINT64_C(0x200000000),&out),ADLN_EINVAL);
}
int main(void)
{
 test_success_and_order();test_failures_and_limit();
 printf("\nADLN LinuxKPI PCI adapter host regression: %d checks, %d failures\n",checks,failures);
 return failures!=0;
}
