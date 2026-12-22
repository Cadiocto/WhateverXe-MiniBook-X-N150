#ifndef ADLN_BAR_INVENTORY_H
#define ADLN_BAR_INVENTORY_H

#include "adln_amd64_pa.h"

/*
 * PCI memory BARs only, one entry per implemented low slot. No I/O ports,
 * ROM, or upper halves of 64-bit BARs. All spans must already be translated
 * to the same CPU physical address space. A raw PCI bus address is not proof.
 */
struct adln_memory_bar {
	unsigned int slot;
	int prefetchable;
	struct adln_range cpu;
};

/*
 * expected_mask and aperture_slot MUST come from independent evidence,
 * never from enumerating the supplied subset. The aperture FB argument is
 * an absolute CPU address range, not a byte offset within the GGTT.
 * Does not verify the PTEs, acquire resources, or authorize takeover.
 */
int adln_amd64_fb_preflight(const struct adln_stolen_candidate *,
    const struct adln_range *, const struct adln_range *, unsigned int,
    unsigned int, const struct adln_memory_bar *, size_t);

#endif
