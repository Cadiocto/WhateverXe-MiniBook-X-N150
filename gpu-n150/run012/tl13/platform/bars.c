/* SPDX-License-Identifier: MIT */
#include <stdint.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
#include "adln-npe-properties.h"
typedef void dev_info_t;
typedef unsigned int uint_t;
typedef struct { uint32_t pci_phys_hi, pci_phys_mid, pci_phys_low,
    pci_size_hi, pci_size_low; } pci_regspec_t;
#define PCI_ADDR_MASK 0x3000000
#define PCI_ADDR_CONFIG 0
#define PCI_ADDR_IO 0x1000000
#define PCI_ADDR_MEM32 0x2000000
#define PCI_ADDR_MEM64 0x3000000
#define PCI_ALIAS_B 0x20000000U
#define PCI_PREFETCH_B 0x40000000U
#define PCI_RELOCAT_B 0x80000000U
#define PCI_CONF_BASE0 16
#define PCI_CONF_BASE4 32
#define PCI_CONF_BASE5 36
#define PCI_CONF_ROM 48
#define PCI_REG_REG_G(x) ((x)&255)
#define PCI_REG_MAKE_BDFR(b,d,f,r) (((b)<<16)|((d)<<11)|((f)<<8)|(r))
#include "image.h"
static bool same(const npe_window_t *offer)
{
	pci_regspec_t r[7], a[6];
	struct lkpi_bar_image image;
	_Static_assert(sizeof(image) == sizeof(offer->image), "image size");
	memcpy(r, capture_regs, sizeof r);
	memcpy(a, capture_assigned, sizeof a);
	assert(lkpi_bar_decode(0x1000, r, 7, a, 6, &image));
	return !memcmp(&image, &offer->image, sizeof image) &&
	    !offer->cpu[4] && lkpi_bar_disjoint(&image, offer->cpu);
}
int main(void)
{
	npe_display_t d = { .limit=(1ULL<<46)-1, .bus={0x6000000000,0x4000000000},
	    .cpu={0x6000000000,0x4000000000}, .size={0x1000000,0x10000000},
	    .io_base=0x3000 };
	npe_window_t prev=before(d), next=after(d);
	assert(!same(&prev) && same(&next));
	unsigned failures=0;
	for (size_t i=0; i<sizeof next.image; ++i) {
		uint8_t *p=(uint8_t *)&next.image+i;
		for (unsigned j=0; j<8; ++j) {
			*p ^= 1U<<j;
			assert(!same(&next));
			*p ^= 1U<<j;
			failures++;
		}
	}
	next.cpu[4]=d.io_base;
	assert(!same(&next));
	printf("CHUWI Gate vs LinuxKPI: old mismatch, new byte match, %u changed bits and port-as-MMIO rejected. RAM only.\n",failures);
}
