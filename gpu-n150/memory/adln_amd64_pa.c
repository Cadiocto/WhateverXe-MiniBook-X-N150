#include "adln_amd64_pa.h"

/*
 * Source baseline c893fd03ad: hat_i86.c computes highest_pfn using
 * mmu_btop((1ull << pa_bits) - 1). The non-PAE path is out of scope.
 * 32..52 is a defensive input envelope for this amd64 candidate, based
 * on the 4 KiB PTE address field. It does not identify a particular CPU.
 */
int
adln_amd64_pa_limit(unsigned int pa_bits, const uint64_t *highest_pfn,
    uint64_t *limit_exclusive)
{
	uint64_t limit;

	if (limit_exclusive == NULL)
		return (ADLN_EINVAL);
	*limit_exclusive = 0;
	if (pa_bits < 32U || pa_bits > 52U)
		return (ADLN_ERANGE);
	limit = UINT64_C(1) << pa_bits;
	if (highest_pfn != NULL &&
	    *highest_pfn != (limit - 1) / ADLN_PAGE_SIZE)
		return (ADLN_ERANGE);
	*limit_exclusive = limit;
	return (ADLN_OK);
}

int
adln_amd64_stolen_prepare(struct pci_dev *pdev, unsigned int pa_bits,
    const uint64_t *highest_pfn, struct adln_stolen_candidate *out)
{
	struct adln_stolen_candidate value = { { 0, 0, 0 }, 0, 0 };
	int error;

	if (out == NULL)
		return (ADLN_EINVAL);
	*out = value;
	error = adln_amd64_pa_limit(pa_bits, highest_pfn,
	    &value.phys_addr_limit_exclusive);
	if (error != ADLN_OK)
		return (error);
	error = adln_illumos_pci_decode_stolen(pdev,
	    value.phys_addr_limit_exclusive, &value.stolen);
	if (error != ADLN_OK)
		return (error);

	/* Linux resource.end is inclusive. Decode guarantees nonempty size. */
	value.resource_end_inclusive = value.stolen.end_exclusive - 1;
	*out = value;
	return (ADLN_OK);
}
