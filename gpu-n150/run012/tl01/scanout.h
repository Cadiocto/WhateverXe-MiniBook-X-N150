/* SPDX-License-Identifier: MIT
 * Passive ADL-N candidate. Serialized caller with immutable, pinned inputs.
 * No register accessor, device entry point, ownership grant or address guessing.
 */
#ifndef TL01_SCANOUT_H
#define TL01_SCANOUT_H
#include "adln_pci_resources.h"
#include "bo.h"
#include "adln_framebuffer_preserve.h"

struct scan_input {
    struct adln_oi_npe_input npe;
    unsigned pa_bits;
    uint64_t highest_pfn;
    uint16_t subsystem_vendor, subsystem_device;
    unsigned revision, primary;
    uint32_t width, height, pitch, bpp;
    uint64_t aperture_pa, framebuffer_pa;
    uint64_t domain, epoch;
    struct adln_pci_cfg_reader saved_config;
    struct adln_fb_hold_ops hold;
    void *cookie;
    /* Check the exclusive mapping generation before and after each access.
     * resolve must bind the entire page to one CPU page in this domain. */
    int (*valid)(void *, uint64_t, uint64_t);
    int (*resolve)(void *, uint64_t, uint64_t, uint64_t, uint64_t *);
};
struct scan_plan {
    struct scan_plan *self;
    struct scan_input in;
    struct adln_range stolen, physical;
    struct adln_range bar[2];
    struct adln_fb_pte_plan plan;
    struct adln_fb_holds holds;
    unsigned int regnum[3];
    unsigned state;
};
#define SCAN_PLAN_INIT {0}
int scan_prepare(struct scan_plan *, const struct scan_input *);
int scan_verify(struct scan_plan *, int (*)(void *, uint64_t, uint64_t *));
/* Passive trace only. All three observations must use this domain epoch.
 * Consumes VERIFIED even on error. scan_drop only releases the snapshot. */
int scan_check_bo(struct scan_plan *,const struct bo_path *,
    const struct bo_observation [3],uint64_t);
int scan_drop(struct scan_plan *);
#endif
