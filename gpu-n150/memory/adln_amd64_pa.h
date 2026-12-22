#ifndef ADLN_AMD64_PA_H
#define ADLN_AMD64_PA_H

#include "adln_illumos_pci_config_adapter.h"

/*
 * Inactive OpenIndiana amd64 candidate. Native PAE, 4 KiB pages.
 * Supply verified physical address bits from the target CPU/kernel.
 * Zero means unavailable. Do not pass DMA/VA bits or guessed defaults.
 * An optional independently observed inclusive highest PFN can be checked.
 * These functions do not obtain or authenticate the inputs.
 */
int adln_amd64_pa_limit(unsigned int, const uint64_t *, uint64_t *);

struct adln_stolen_candidate {
	struct adln_range stolen;
	uint64_t phys_addr_limit_exclusive;
	uint64_t resource_end_inclusive;
};

/* Prepare a value only. No BAR validation, ownership or publication. */
int adln_amd64_stolen_prepare(struct pci_dev *, unsigned int,
    const uint64_t *, struct adln_stolen_candidate *);

#endif
