#ifndef ADLN_ILLUMOS_PCI_CONFIG_ADAPTER_H
#define ADLN_ILLUMOS_PCI_CONFIG_ADAPTER_H
#include <stdint.h>
struct pci_dev;
struct adln_range;
/*
 * Inactive LinuxKPI PCI-config adapter for Alder Lake-N 46D4.
 * phys_addr_limit_exclusive must be a separately proven CPU physical-address
 * ceiling. Zero means unknown and is rejected; DMA mask values are not accepted
 * as substitutes without independent proof.
 */
int adln_illumos_pci_decode_stolen(struct pci_dev *pdev,
    uint64_t phys_addr_limit_exclusive, struct adln_range *out);
#endif
