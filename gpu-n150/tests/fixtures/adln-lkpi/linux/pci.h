#ifndef ADLN_TEST_LINUX_PCI_H
#define ADLN_TEST_LINUX_PCI_H
#include <stdint.h>
typedef uint16_t u16;
typedef uint32_t u32;
struct pci_dev {
 u16 vendor;
 u16 device;
 u16 ggc;
 u32 bsm_dw0;
 u32 bsm_dw1;
 int fail_offset;
 int fail_error;
 unsigned int read_count;
 int read_offsets[3];
 int read_widths[3];
};
int pci_read_config_word(const struct pci_dev *pdev, int where, u16 *value);
int pci_read_config_dword(const struct pci_dev *pdev, int where, u32 *value);
#endif
