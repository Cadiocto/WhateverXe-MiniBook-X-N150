#ifndef ADLN_FRAMEBUFFER_PRESERVE_H
#define ADLN_FRAMEBUFFER_PRESERVE_H

#include "adln_stolen_memory.h"

#define ADLN_FB_MAX_PAGES 16384U
#define ADLN_FB_PTE_PRESENT 0x01U
#define ADLN_FB_PTE_LOCAL   0x02U

enum adln_fb_status {
    ADLN_FB_OK = 0,
    ADLN_FB_EINVAL = -100,
    ADLN_FB_ERANGE = -101,
    ADLN_FB_EPTE_READ = -102,
    ADLN_FB_EPTE_ABSENT = -103,
    ADLN_FB_EPTE_LOCAL = -104,
    ADLN_FB_EPTE_TYPE = -105,
    ADLN_FB_ENONCONTIG = -106,
    ADLN_FB_EACQUIRE = -107
};

struct adln_fb_pte {
    uint64_t physical_page;
    uint32_t flags;
    uint32_t memory_type;
};

struct adln_fb_pte_plan {
    uint64_t ggtt_offset;       /* byte offset inside the GGTT BAR aperture */
    uint64_t ggtt_aperture_size;
    uint64_t physical_start;    /* CPU physical address derived from PTEs */
    uint64_t size;
    uint64_t cpu_pa_limit_exclusive;
    uint32_t expected_memory_type;
};

typedef int (*adln_fb_read_pte_fn)(void *, uint64_t, struct adln_fb_pte *);

enum adln_fb_hold_kind {
    ADLN_FB_HOLD_STOLEN_RESERVATION = 0,
    ADLN_FB_HOLD_GGTT_RESERVATION = 1,
    ADLN_FB_HOLD_FRAMEBUFFER_REF = 2,
    ADLN_FB_HOLD_VMA_PIN = 3,
    ADLN_FB_HOLD_FENCE_PIN = 4,
    ADLN_FB_HOLD_RUNTIME_PM = 5,
    ADLN_FB_HOLD_COUNT = 6
};

struct adln_fb_hold_ops {
    /* On failure, acquire must leave that resource unowned. */
    int (*acquire)(void *, enum adln_fb_hold_kind);
    void (*release)(void *, enum adln_fb_hold_kind);
};

/* Initialize before first use; a non-empty object cannot be reused for acquire. */
#define ADLN_FB_HOLDS_INIT { 0U }
struct adln_fb_holds { uint32_t acquired_mask; };

int adln_fb_pte_preflight(const struct adln_fb_pte_plan *,
    const struct adln_range *, adln_fb_read_pte_fn, void *,
    struct adln_range *);
int adln_fb_holds_acquire(const struct adln_fb_hold_ops *, void *,
    struct adln_fb_holds *);
void adln_fb_holds_release(const struct adln_fb_hold_ops *, void *,
    struct adln_fb_holds *);
int adln_fb_prepare(const struct adln_fb_pte_plan *, const struct adln_range *,
    adln_fb_read_pte_fn, void *, const struct adln_fb_hold_ops *, void *,
    struct adln_fb_holds *, struct adln_range *);

#endif
