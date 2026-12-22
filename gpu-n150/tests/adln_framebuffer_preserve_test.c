#include "adln_framebuffer_preserve.h"
#include <stdio.h>
#include <string.h>

#define MAX_PAGES 8U
#define MEMTYPE_WB 1U
#define MEMTYPE_UC 2U

static unsigned int checks, failures;
static uint32_t live_hold_mask;
static int expect_all_holds_for_pte;
static unsigned int pte_reads_without_holds;
#define CHECK(x) do { \
    ++checks; \
    if (!(x)) { \
        ++failures; \
        (void)fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); \
    } \
} while (0)

struct fake_ptes {
    struct adln_fb_pte pages[MAX_PAGES];
    unsigned int count;
    int fail_index;
    unsigned int reads;
    uint64_t last_ggtt;
};

static int
read_fake_pte(void *context, uint64_t ggtt, struct adln_fb_pte *out)
{
    struct fake_ptes *f = context;
    unsigned int index;

    if (f == NULL || out == NULL || ggtt < UINT64_C(0x200000))
        return (-1);
    index = (unsigned int)((ggtt - UINT64_C(0x200000)) / ADLN_PAGE_SIZE);
    f->reads++;
    f->last_ggtt = ggtt;
    if (expect_all_holds_for_pte &&
        live_hold_mask != (((uint32_t)1U << ADLN_FB_HOLD_COUNT) - 1U))
        pte_reads_without_holds++;
    if (f->fail_index >= 0 && index == (unsigned int)f->fail_index)
        return (-1);
    if (index >= f->count)
        return (-1);
    *out = f->pages[index];
    return (0);
}

struct fake_holds {
    int fail_kind;
    unsigned int acquire_count[ADLN_FB_HOLD_COUNT];
    unsigned int release_count[ADLN_FB_HOLD_COUNT];
    int release_order[ADLN_FB_HOLD_COUNT];
    unsigned int release_order_count;
};

static int
fake_acquire(void *context, enum adln_fb_hold_kind kind)
{
    struct fake_holds *f = context;
    f->acquire_count[kind]++;
    if ((int)kind == f->fail_kind)
        return (-70 - (int)kind);
    live_hold_mask |= (uint32_t)1U << (unsigned int)kind;
    return (0);
}

static void
fake_release(void *context, enum adln_fb_hold_kind kind)
{
    struct fake_holds *f = context;
    f->release_count[kind]++;
    f->release_order[f->release_order_count++] = (int)kind;
    live_hold_mask &= ~((uint32_t)1U << (unsigned int)kind);
}

static const struct adln_fb_hold_ops hold_ops = { fake_acquire, fake_release };

static void
init_plan(struct adln_fb_pte_plan *plan, struct adln_range *stolen,
    struct fake_ptes *ptes)
{
    unsigned int i;
    *plan = (struct adln_fb_pte_plan){
        UINT64_C(0x200000), UINT64_C(0x1000000),
        UINT64_C(0x40000000), (uint64_t)4 * ADLN_PAGE_SIZE,
        UINT64_C(1) << 40, MEMTYPE_WB
    };
    *stolen = (struct adln_range){ UINT64_C(0x40000000),
        UINT64_C(0x04000000), UINT64_C(0x44000000) };
    memset(ptes, 0, sizeof (*ptes));
    ptes->count = 4;
    ptes->fail_index = -1;
    for (i = 0; i < ptes->count; ++i) {
        ptes->pages[i].physical_page = plan->physical_start +
            (uint64_t)i * ADLN_PAGE_SIZE;
        ptes->pages[i].flags = ADLN_FB_PTE_PRESENT;
        ptes->pages[i].memory_type = MEMTYPE_WB;
    }
}

static void
pte_failures(void)
{
    struct adln_fb_pte_plan plan;
    struct adln_range stolen, physical = { 1, 2, 3 };
    struct fake_ptes ptes;
    unsigned int fail_at[] = { 0, 2, 3 };
    size_t i;

    init_plan(&plan, &stolen, &ptes);
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_OK);
    CHECK(physical.start == plan.physical_start);
    CHECK(physical.size == plan.size);
    CHECK(physical.end_exclusive == plan.physical_start + plan.size);

    for (i = 0; i < sizeof (fail_at) / sizeof (fail_at[0]); ++i) {
        init_plan(&plan, &stolen, &ptes);
        ptes.fail_index = (int)fail_at[i];
        physical = (struct adln_range){ 1, 2, 3 };
        CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
            &physical) == ADLN_FB_EPTE_READ);
        CHECK(physical.start == 0 && physical.size == 0 &&
            physical.end_exclusive == 0);
        CHECK(ptes.reads == fail_at[i] + 1);
    }

    init_plan(&plan, &stolen, &ptes);
    ptes.pages[0].flags = 0;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_EPTE_ABSENT);
    init_plan(&plan, &stolen, &ptes);
    ptes.pages[0].flags |= 0x80U;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_EINVAL);
    init_plan(&plan, &stolen, &ptes);
    ptes.pages[2].flags |= ADLN_FB_PTE_LOCAL;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_EPTE_LOCAL);
    init_plan(&plan, &stolen, &ptes);
    ptes.pages[1].memory_type = MEMTYPE_UC;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_EPTE_TYPE);
    init_plan(&plan, &stolen, &ptes);
    ptes.pages[3].physical_page += ADLN_PAGE_SIZE;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ENONCONTIG);
    init_plan(&plan, &stolen, &ptes);
    ptes.pages[0].physical_page += ADLN_PAGE_SIZE;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ENONCONTIG);
}

static void
range_failures(void)
{
    struct adln_fb_pte_plan plan;
    struct adln_range stolen, physical;
    struct fake_ptes ptes;

    init_plan(&plan, &stolen, &ptes);
    plan.cpu_pa_limit_exclusive = 0;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    plan.cpu_pa_limit_exclusive = UINT64_C(1) << 53;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    plan.cpu_pa_limit_exclusive = (UINT64_C(1) << 40) - ADLN_PAGE_SIZE;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    stolen.start += ADLN_PAGE_SIZE;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    plan.ggtt_offset = UINT64_MAX - ADLN_PAGE_SIZE + 1;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    plan.ggtt_offset = plan.ggtt_aperture_size;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    plan.physical_start = UINT64_MAX - ADLN_PAGE_SIZE + 1;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    plan.physical_start += 1;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_EINVAL);
    init_plan(&plan, &stolen, &ptes);
    plan.size -= 1;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_EINVAL);
    init_plan(&plan, &stolen, &ptes);
    stolen.end_exclusive++;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
    init_plan(&plan, &stolen, &ptes);
    stolen.size = ADLN_FB_MAX_PAGES * ADLN_PAGE_SIZE + ADLN_PAGE_SIZE;
    stolen.end_exclusive = stolen.start + stolen.size;
    plan.size = stolen.size;
    ptes.count = MAX_PAGES;
    CHECK(adln_fb_pte_preflight(&plan, &stolen, read_fake_pte, &ptes,
        &physical) == ADLN_FB_ERANGE);
}

static void
hold_rollback(void)
{
    struct fake_holds fake;
    struct adln_fb_holds holds = ADLN_FB_HOLDS_INIT;
    unsigned int i;
    struct adln_fb_pte_plan plan;
    struct adln_range stolen, physical;
    struct fake_ptes ptes;

    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = ADLN_FB_HOLD_GGTT_RESERVATION;
    CHECK(adln_fb_holds_acquire(&hold_ops, &fake, &holds) ==
        -70 - ADLN_FB_HOLD_GGTT_RESERVATION);
    CHECK(holds.acquired_mask == 0);
    CHECK(fake.acquire_count[ADLN_FB_HOLD_STOLEN_RESERVATION] == 1);
    CHECK(fake.acquire_count[ADLN_FB_HOLD_GGTT_RESERVATION] == 1);
    CHECK(fake.release_count[ADLN_FB_HOLD_STOLEN_RESERVATION] == 1);
    CHECK(fake.release_count[ADLN_FB_HOLD_RUNTIME_PM] == 1);
    CHECK(fake.release_count[ADLN_FB_HOLD_FRAMEBUFFER_REF] == 1);
    CHECK(fake.release_count[ADLN_FB_HOLD_GGTT_RESERVATION] == 0);
    CHECK(fake.release_order_count == 3);
    CHECK(fake.release_order[0] == ADLN_FB_HOLD_STOLEN_RESERVATION);
    CHECK(fake.release_order[1] == ADLN_FB_HOLD_RUNTIME_PM);
    CHECK(fake.release_order[2] == ADLN_FB_HOLD_FRAMEBUFFER_REF);

    /* Inject failure at every later ownership step. Only earlier holds unwind. */
    for (i = ADLN_FB_HOLD_FRAMEBUFFER_REF; i < ADLN_FB_HOLD_COUNT; ++i) {
        unsigned int j, acquired = 0;
        memset(&fake, 0, sizeof (fake));
        fake.fail_kind = (int)i;
        CHECK(adln_fb_holds_acquire(&hold_ops, &fake, &holds) == -70 - (int)i);
        CHECK(holds.acquired_mask == 0);
        for (j = 0; j < ADLN_FB_HOLD_COUNT; ++j) {
            CHECK(fake.release_count[j] == (j < i ? 1U : 0U));
            acquired += fake.acquire_count[j];
        }
        CHECK(acquired == i + 1);
        CHECK(fake.release_order_count == i);
        for (j = 0; j < i; ++j)
            CHECK(fake.release_order[j] == (int)(i - j - 1));
    }

    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = -1;
    CHECK(adln_fb_holds_acquire(&hold_ops, &fake, &holds) == ADLN_FB_OK);
    CHECK(holds.acquired_mask == ((1U << ADLN_FB_HOLD_COUNT) - 1U));
    adln_fb_holds_release(&hold_ops, &fake, &holds);
    CHECK(holds.acquired_mask == 0);
    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i)
        CHECK(fake.release_count[i] == 1);
    adln_fb_holds_release(&hold_ops, &fake, &holds);
    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i)
        CHECK(fake.release_count[i] == 1);

    /* A non-empty hold set cannot be overwritten by a second acquire. */
    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = -1;
    holds.acquired_mask = 1U << ADLN_FB_HOLD_VMA_PIN;
    CHECK(adln_fb_holds_acquire(&hold_ops, &fake, &holds) == ADLN_FB_EINVAL);
    CHECK(holds.acquired_mask == (1U << ADLN_FB_HOLD_VMA_PIN));
    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i)
        CHECK(fake.acquire_count[i] == 0 && fake.release_count[i] == 0);
    adln_fb_holds_release(&hold_ops, &fake, &holds);
    CHECK(holds.acquired_mask == 0);
    CHECK(fake.release_count[ADLN_FB_HOLD_VMA_PIN] == 1);
    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i)
        CHECK(fake.release_count[i] == (i == ADLN_FB_HOLD_VMA_PIN ? 1U : 0U));

    /* Combined prepare must reject a non-empty hold set before reading PTEs. */
    init_plan(&plan, &stolen, &ptes);
    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = -1;
    holds.acquired_mask = 1U << ADLN_FB_HOLD_FENCE_PIN;
    ptes.reads = 0;
    physical = (struct adln_range){ 10, 20, 30 };
    CHECK(adln_fb_prepare(&plan, &stolen, read_fake_pte, &ptes,
        &hold_ops, &fake, &holds, &physical) == ADLN_FB_EINVAL);
    CHECK(holds.acquired_mask == (1U << ADLN_FB_HOLD_FENCE_PIN));
    CHECK(ptes.reads == 0);
    CHECK(physical.start == 0 && physical.size == 0 &&
        physical.end_exclusive == 0);
    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i)
        CHECK(fake.acquire_count[i] == 0 && fake.release_count[i] == 0);
    adln_fb_holds_release(&hold_ops, &fake, &holds);
    CHECK(holds.acquired_mask == 0);
    CHECK(fake.release_count[ADLN_FB_HOLD_FENCE_PIN] == 1);

    /*
     * PTE failure occurs only after every hold is live. All holds then unwind
     * exactly once in reverse dependency order.
     */
    init_plan(&plan, &stolen, &ptes);
    ptes.fail_index = 1;
    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = -1;
    live_hold_mask = 0;
    expect_all_holds_for_pte = 1;
    pte_reads_without_holds = 0;
    CHECK(adln_fb_prepare(&plan, &stolen, read_fake_pte, &ptes,
        &hold_ops, &fake, &holds, &physical) == ADLN_FB_EPTE_READ);
    CHECK(holds.acquired_mask == 0);
    CHECK(physical.start == 0 && physical.size == 0 &&
        physical.end_exclusive == 0);
    CHECK(ptes.reads == 2);
    CHECK(pte_reads_without_holds == 0);
    CHECK(live_hold_mask == 0);
    CHECK(fake.release_order_count == ADLN_FB_HOLD_COUNT);
    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i) {
        CHECK(fake.acquire_count[i] == 1);
        CHECK(fake.release_count[i] == 1);
        CHECK(fake.release_order[i] == (int)(ADLN_FB_HOLD_COUNT - i - 1));
    }

    /* Successful prepare retains all holds until the caller releases them. */
    init_plan(&plan, &stolen, &ptes);
    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = -1;
    live_hold_mask = 0;
    ptes.reads = 0;
    pte_reads_without_holds = 0;
    CHECK(adln_fb_prepare(&plan, &stolen, read_fake_pte, &ptes,
        &hold_ops, &fake, &holds, &physical) == ADLN_FB_OK);
    CHECK(ptes.reads == 4 && pte_reads_without_holds == 0);
    CHECK(holds.acquired_mask == (((uint32_t)1U << ADLN_FB_HOLD_COUNT) - 1U));
    CHECK(physical.start == plan.physical_start && physical.size == plan.size);
    CHECK(live_hold_mask == holds.acquired_mask);
    CHECK(adln_fb_holds_release(&hold_ops, &fake, &holds) == ADLN_FB_OK);
    CHECK(holds.acquired_mask == 0 && live_hold_mask == 0);

    /* Runtime-PM acquisition failure prevents all PTE reads. */
    init_plan(&plan, &stolen, &ptes);
    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = ADLN_FB_HOLD_RUNTIME_PM;
    live_hold_mask = 0;
    ptes.reads = 0;
    CHECK(adln_fb_prepare(&plan, &stolen, read_fake_pte, &ptes,
        &hold_ops, &fake, &holds, &physical) == -70 - ADLN_FB_HOLD_RUNTIME_PM);
    CHECK(holds.acquired_mask == 0 && physical.start == 0);
    CHECK(ptes.reads == 0 && live_hold_mask == 0);
    CHECK(fake.release_count[ADLN_FB_HOLD_FRAMEBUFFER_REF] == 1);
    CHECK(fake.release_count[ADLN_FB_HOLD_RUNTIME_PM] == 0);
    expect_all_holds_for_pte = 0;

    /* Unknown mask bits must fail closed without releasing recognized bits. */
    memset(&fake, 0, sizeof (fake));
    fake.fail_kind = -1;
    holds.acquired_mask = (((uint32_t)1U << ADLN_FB_HOLD_COUNT) |
        ((uint32_t)1U << ADLN_FB_HOLD_FRAMEBUFFER_REF));
    CHECK(adln_fb_holds_release(&hold_ops, &fake, &holds) == ADLN_FB_EINVAL);
    CHECK(holds.acquired_mask == (((uint32_t)1U << ADLN_FB_HOLD_COUNT) |
        ((uint32_t)1U << ADLN_FB_HOLD_FRAMEBUFFER_REF)));
    for (i = 0; i < ADLN_FB_HOLD_COUNT; ++i)
        CHECK(fake.release_count[i] == 0);
    holds.acquired_mask = 0;
}

int
main(void)
{
    pte_failures();
    range_failures();
    hold_rollback();
    (void)printf("Synthetic framebuffer/PTE/rollback checks: %u, failures: %u\n",
        checks, failures);
    return (failures != 0);
}
