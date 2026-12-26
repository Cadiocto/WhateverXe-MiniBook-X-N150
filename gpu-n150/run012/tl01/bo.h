/* SPDX-License-Identifier: MIT
 * Offline verifier, single writer. Inputs are saved copies, no commands.
 * One private 4 KiB page in an isolated 48-bit PPGTT, no public mmap.
 */
#ifndef TL01_BO_H
#define TL01_BO_H
#include <stdint.h>
#include <stddef.h>
struct proof_page {
    uint64_t dma, cpu, epoch, domain;
    uint32_t length;
};
/* Tables and writable scratch bytes must be freshly captured on each
 * observation, after synchronizing all mappings. Host-only storage. */
struct bo_snapshot {
    uint64_t table[4][512];    /* root to leaf */
    uint64_t filler[3][512];   /* tables for scratch[1] through scratch[3] */
    uint8_t bytes[65536];      /* scratch[0], first length bytes */
};
struct bo_path {
    uint64_t domain, epoch, va, root_dma, limit, object, context, seqno;
    uint64_t protected_pa, protected_end;
    unsigned pat, word;
    uint32_t expected;
    struct proof_page pages[5]; /* PML4, PDP, PD, PT, BO */
    unsigned has_scratch; /* 0 is a synthetic zero-hole control only */
    struct proof_page scratch[4]; /* private data, PT, PD, PDP */
};
struct bo_observation {
    uint64_t domain, epoch, object, context, seqno;
    uint64_t interrupt_counter, completed_irq_seqno, time_ns;
    uint64_t cpu_sync_generation;
    int fence_status;  /* 0 pending, 1 complete, <0 failed */
    int access_error;
    uint32_t page[1024];
    const struct bo_snapshot *image;
};
enum bo_event { CONTROL, RESULT };
struct bo_check {
    struct bo_check *self;
    unsigned state;
    uint64_t deadline;
    struct bo_path path;
    struct bo_observation before;
};
int bo_open(struct bo_check *, const struct bo_path *,
    const struct bo_observation *, uint64_t);
int bo_observe(struct bo_check *, enum bo_event, const struct bo_observation *);
int bo_retained(const struct bo_check *);
#endif
