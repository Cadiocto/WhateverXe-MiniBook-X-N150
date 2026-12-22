#include "adln_bar_inventory.h"

#define ADLN_STD_BARS 6U

int
adln_amd64_fb_preflight(const struct adln_stolen_candidate *candidate,
    const struct adln_range *fb_aperture, const struct adln_range *fb_physical,
    unsigned int expected_mask, unsigned int aperture_slot,
    const struct adln_memory_bar *bars, size_t count)
{
	struct adln_range spans[ADLN_STD_BARS];
	const struct adln_range *aperture = NULL;
	uint64_t limit;
	unsigned int seen = 0;
	size_t i, j;
	int error;

	if (candidate == NULL || bars == NULL || count == 0 ||
	    count > ADLN_STD_BARS || expected_mask == 0 ||
	    expected_mask >= (1U << ADLN_STD_BARS) ||
	    aperture_slot >= ADLN_STD_BARS ||
	    (expected_mask & (1U << aperture_slot)) == 0)
		return (ADLN_EINVAL);

	limit = candidate->phys_addr_limit_exclusive;
	if (limit < (UINT64_C(1) << 32) || limit > (UINT64_C(1) << 52) ||
	    (limit & (limit - 1)) != 0)
		return (ADLN_ERANGE);
	error = adln_range_validate(&candidate->stolen, limit, ADLN_BSM_ALIGN);
	if (error != ADLN_OK)
		return (error);
	if (candidate->resource_end_inclusive !=
	    candidate->stolen.end_exclusive - 1)
		return (ADLN_EINVAL);

	for (i = 0; i < count; ++i) {
		unsigned int slot = bars[i].slot;
		unsigned int bit;

		if (slot >= ADLN_STD_BARS ||
		    (bars[i].prefetchable != 0 && bars[i].prefetchable != 1))
			return (ADLN_EINVAL);
		bit = 1U << slot;
		if ((expected_mask & bit) == 0 || (seen & bit) != 0)
			return (ADLN_EINVAL);
		seen |= bit;
		spans[i] = bars[i].cpu;
		error = adln_range_validate(&spans[i], limit,
		    slot == aperture_slot ? ADLN_PAGE_SIZE : 1);
		if (error != ADLN_OK)
			return (error);
		if (slot == aperture_slot)
			aperture = &spans[i];
		for (j = 0; j < i; ++j) {
			if (spans[i].start < spans[j].end_exclusive &&
			    spans[j].start < spans[i].end_exclusive)
				return (ADLN_EOVERLAP);
		}
	}
	if (seen != expected_mask || aperture == NULL)
		return (ADLN_EINVAL);
	return (adln_framebuffer_guard_validate(fb_aperture, fb_physical,
	    &candidate->stolen, aperture, spans, count));
}
