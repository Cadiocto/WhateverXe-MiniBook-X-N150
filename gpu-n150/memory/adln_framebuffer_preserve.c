#include "adln_framebuffer_preserve.h"
#if defined(_KERNEL) && defined(__illumos__)
#include <sys/systm.h>
#else
#include <string.h>
#endif

static int
add_u64(uint64_t a, uint64_t b, uint64_t *out)
{
    if (out == NULL || b > UINT64_MAX - a)
        return (ADLN_FB_ERANGE);
    *out = a + b;
    return (ADLN_FB_OK);
}

static int
range_contains(const struct adln_range *outer, uint64_t start, uint64_t size)
{
    uint64_t end;

    if (outer == NULL || outer->start == 0 || outer->size == 0 || size == 0)
        return (ADLN_FB_EINVAL);
    if (add_u64(outer->start, outer->size, &end) != ADLN_FB_OK ||
        end != outer->end_exclusive)
        return (ADLN_FB_ERANGE);
    if (start < outer->start || add_u64(start, size, &end) != ADLN_FB_OK ||
        end > outer->end_exclusive)
        return (ADLN_FB_ERANGE);
    return (ADLN_FB_OK);
}

int
adln_fb_pte_preflight(const struct adln_fb_pte_plan *plan,
    const struct adln_range *stolen, adln_fb_read_pte_fn read_pte,
    void *context, struct adln_range *physical_out)
{
    struct adln_range result = { 0, 0, 0 };
    uint64_t ggtt_end, phys_end, expected;
    uint64_t page_count, i;
    int error;

    if (physical_out == NULL)
        return (ADLN_FB_EINVAL);
    *physical_out = result;
    if (plan == NULL || stolen == NULL || read_pte == NULL ||
        plan->size == 0 ||
        (plan->ggtt_offset & (ADLN_PAGE_SIZE - 1)) != 0 ||
        (plan->physical_start & (ADLN_PAGE_SIZE - 1)) != 0 ||
        (plan->size & (ADLN_PAGE_SIZE - 1)) != 0 ||
        plan->ggtt_aperture_size == 0)
        return (ADLN_FB_EINVAL);
    if (plan->cpu_pa_limit_exclusive < (UINT64_C(1) << 32) ||
        plan->cpu_pa_limit_exclusive > (UINT64_C(1) << 52) ||
        (plan->cpu_pa_limit_exclusive &
        (plan->cpu_pa_limit_exclusive - 1)) != 0)
        return (ADLN_FB_ERANGE);
    error = adln_range_validate(stolen, plan->cpu_pa_limit_exclusive,
        ADLN_BSM_ALIGN);
    if (error != ADLN_OK)
        return (ADLN_FB_ERANGE);
    error = add_u64(plan->ggtt_offset, plan->size, &ggtt_end);
    if (error != ADLN_FB_OK || ggtt_end > plan->ggtt_aperture_size)
        return (ADLN_FB_ERANGE);
    error = add_u64(plan->physical_start, plan->size, &phys_end);
    if (error != ADLN_FB_OK || phys_end > plan->cpu_pa_limit_exclusive)
        return (ADLN_FB_ERANGE);
    error = range_contains(stolen, plan->physical_start, plan->size);
    if (error != ADLN_FB_OK)
        return (error);

    page_count = plan->size / ADLN_PAGE_SIZE;
    if (page_count == 0 || page_count > ADLN_FB_MAX_PAGES)
        return (ADLN_FB_ERANGE);

    for (i = 0; i < page_count; ++i) {
        struct adln_fb_pte pte;
        uint64_t ggtt_address;

        error = add_u64(plan->ggtt_offset, i * ADLN_PAGE_SIZE,
            &ggtt_address);
        if (error != ADLN_FB_OK)
            return (error);
        (void)memset(&pte, 0, sizeof (pte));
        if (read_pte(context, ggtt_address, &pte) != 0)
            return (ADLN_FB_EPTE_READ);
        if ((pte.flags & ~(ADLN_FB_PTE_PRESENT | ADLN_FB_PTE_LOCAL)) != 0)
            return (ADLN_FB_EINVAL);
        if ((pte.flags & ADLN_FB_PTE_PRESENT) == 0)
            return (ADLN_FB_EPTE_ABSENT);
        if ((pte.flags & ADLN_FB_PTE_LOCAL) != 0)
            return (ADLN_FB_EPTE_LOCAL);
        if (pte.memory_type != plan->expected_memory_type)
            return (ADLN_FB_EPTE_TYPE);
        error = add_u64(plan->physical_start, i * ADLN_PAGE_SIZE,
            &expected);
        if (error != ADLN_FB_OK)
            return (error);
        if (pte.physical_page != expected)
            return (ADLN_FB_ENONCONTIG);
    }

    result.start = plan->physical_start;
    result.size = plan->size;
    result.end_exclusive = phys_end;
    *physical_out = result;
    return (ADLN_FB_OK);
}

int
adln_fb_holds_release(const struct adln_fb_hold_ops *ops, void *context,
    struct adln_fb_holds *holds)
{
    uint32_t valid_mask = ((uint32_t)1U << ADLN_FB_HOLD_COUNT) - 1U;
    int i;

    if (holds == NULL || (holds->acquired_mask & ~valid_mask) != 0)
        return (ADLN_FB_EINVAL);
    if (holds->acquired_mask == 0)
        return (ADLN_FB_OK);
    if (ops == NULL || ops->release == NULL)
        return (ADLN_FB_EINVAL);

    for (i = ADLN_FB_HOLD_COUNT - 1; i >= 0; --i) {
        uint32_t bit = (uint32_t)1U << (unsigned int)i;
        if ((holds->acquired_mask & bit) != 0) {
            ops->release(context, (enum adln_fb_hold_kind)i);
            holds->acquired_mask &= ~bit;
        }
    }
    return (ADLN_FB_OK);
}

int
adln_fb_holds_acquire(const struct adln_fb_hold_ops *ops, void *context,
    struct adln_fb_holds *holds)
{
    unsigned int i;

    if (holds == NULL || holds->acquired_mask != 0)
        return (ADLN_FB_EINVAL);
    if (ops == NULL || ops->acquire == NULL || ops->release == NULL)
        return (ADLN_FB_EINVAL);

    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i) {
        uint32_t bit = (uint32_t)1U << i;
        int error = ops->acquire(context, (enum adln_fb_hold_kind)i);
        if (error != 0) {
            adln_fb_holds_release(ops, context, holds);
            return (error);
        }
        holds->acquired_mask |= bit;
    }
    return (ADLN_FB_OK);
}

int
adln_fb_prepare(const struct adln_fb_pte_plan *plan,
    const struct adln_range *stolen, adln_fb_read_pte_fn read_pte,
    void *read_context, const struct adln_fb_hold_ops *ops,
    void *hold_context, struct adln_fb_holds *holds,
    struct adln_range *physical_out)
{
    struct adln_range physical = { 0, 0, 0 };
    int error, release_error;

    if (physical_out == NULL || holds == NULL)
        return (ADLN_FB_EINVAL);
    *physical_out = physical;
    /* Do not discard ownership from an earlier successful acquisition. */
    if (holds->acquired_mask != 0)
        return (ADLN_FB_EINVAL);

    /*
     * The mapping/power lease must exist before the first PTE read. Keep all
     * holds until preflight has completed so that neither the read mapping nor
     * the underlying framebuffer can be replaced during the scan.
     */
    error = adln_fb_holds_acquire(ops, hold_context, holds);
    if (error != ADLN_FB_OK)
        return (error);

    error = adln_fb_pte_preflight(plan, stolen, read_pte, read_context,
        &physical);
    if (error != ADLN_FB_OK) {
        release_error = adln_fb_holds_release(ops, hold_context, holds);
        if (release_error != ADLN_FB_OK)
            return (release_error);
        return (error);
    }
    *physical_out = physical;
    return (ADLN_FB_OK);
}
