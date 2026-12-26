/*
 * Host harness only. Keep the actual private lkpi_pdev layout, functions
 * and errno conversions. The device is a RAM object supplied by ram.c.
 * No attach, DMA, MMIO or PCI methods are called here.
 */
#include "lkpi_pci.c"

static struct lkpi_pdev host_lp;
static struct lkpi_pci_grant host_grant;
const void *
host_setup(dev_info_t *dip, uint64_t gen)
{
	host_grant = (struct lkpi_pci_grant){ .dip = dip, .generation = gen };
	host_lp = (struct lkpi_pdev){ .lp_grant = &host_grant };
	host_lp.lp_pdev.dev.lkpi_dip = dip;
	return (&host_grant);
}

int
host_path(unsigned op, uint64_t gen, uint64_t *result)
{
	int err;

	*result = 0;
	if (op == 0 || op == 5) {
		bool terminal = op == 5;
		host_lp.lp_master_state = terminal ?
		    LKPI_MASTER_RELEASE_PENDING : LKPI_MASTER_UNCLAIMED;
		host_lp.lp_generation = terminal ? gen : 0;
		host_lp.lp_owner = terminal ? host_lp.lp_grant : NULL;
		host_lp.lp_claim_done = terminal;
		err = lkpi_pci_revoke_capability(&host_lp);
		if (err == 0 && terminal)
			*result = gen;
	} else {
		err = lkpi_pci_owner_step(&host_grant, op - 1, gen, result);
	}
	return (err);
}
