/* Offline value model only. No driver linkage, I/O, allocation or mappings. */
#ifndef OI_N150_OFFLINE_H
#define OI_N150_OFFLINE_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#define MIB UINT64_C(1048576)
#define PAGE_BYTES UINT64_C(4096)
/* Captured DMAR host width 0x26 + 1. Independent of the PCI DMA mask. */
#define PA_TOP ((UINT64_C(1) << 39) - 1)
#define DMA_TOP ((UINT64_C(1) << 39) - 1)
#define GPU_TOP ((UINT64_C(1) << 48) - 1)
#define SCAN_BYTES (UINT64_C(4800) * 1920)
enum space { UNKNOWN, PA, CPU_VA, IOVA, GPU_VA, IO_PORT };
struct span { enum space kind; uint64_t start, bytes; };
struct identity {
    uint32_t vendor, device, subvendor, subdevice, revision, class_code;
    uint32_t segment, bus, slot, function;
    struct span mmio, aperture, io;
    bool mem64_0, mem64_2, prefetch_0, prefetch_2;
};
enum result { MATCH_OFFLINE, BAD_ID, BAD_STEP, BAD_BDF, BAD_BAR, NO_PROOF,
    BAD_GMS, BAD_ADDRESS, BAD_RESERVE, BAR_CONFLICT, RMRR_CONFLICT, FB_CONFLICT,
    RESERVED_CONFLICT, BAD_DOMAIN, BAD_COOKIE, BAD_VA };
struct memory {
    bool stable_config, complete_map, translation_known, fb_pinned;
    uint32_t low, high, ggc;
    struct span ownership, rmrr, scanout;
    size_t count;
    struct span excluded[8];
};
struct binding {
    struct span page, cpu, cookie, gpu;
    uint64_t domain, device_domain, generation, bound_generation;
    bool pinned, cookie_valid, bounced, in_flight, coherent_or_synced;
};
enum result classify(const struct identity *);
enum result stolen(const struct identity *, const struct memory *, struct span *);
enum result check_binding(const struct binding *);
bool rotate(uint32_t, uint32_t, unsigned, uint32_t, uint64_t *);
#endif
