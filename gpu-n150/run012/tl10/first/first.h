// SPDX-License-Identifier: MIT
#ifndef TL10_FIRST_H
#define TL10_FIRST_H

#include <stdint.h>
#include <stdbool.h>

/* Internal to the dedicated CHECK-3 client, no public ioctl or wire layout. */
struct first_id { uint32_t word[4]; };
struct first_ticket {
    struct first_id id;
    uint64_t owner, generation, context, domain, console, device;
    uint32_t bdf, segment, vendor, product, subvendor, subproduct, revision;
    bool exclusive, pinned, authorized, image_ok;
};

struct first_binding {
    struct first_ticket ticket;
    uint64_t gem, arm;
    uint32_t name, bytes, offset, range;
};

struct first_submission {
    struct first_binding binding;
    uint64_t timeline, seqno, fence;
};

/* The observer must resolve the actual Iris job, not just a busy counter. */
struct first_engine {
    struct first_binding binding;
    uint64_t timeline, retired, fence;
    uint32_t engine_class, instance, dispatches;
    bool iris, hw_completion, shader_verified, target_written, reset, fault;
};
struct first_stop {
    struct first_ticket ticket;
    uint64_t idle_generation, drain_generation;
    bool gt_guc_idle, independent_drain, cpu_revoked, safe_to_release;
};
enum first_status {
    FIRST_DISABLED = 1, FIRST_SPENT, FIRST_ENTROPY, FIRST_OWNER, FIRST_CONTEXT,
    FIRST_GL, FIRST_ARM, FIRST_CLOCK, FIRST_DEADLINE, FIRST_PROVENANCE,
    FIRST_DATA, FIRST_STOP, FIRST_CONTROL, FIRST_COMPUTE_ONLY
};
struct first_result {
    struct first_id id;
    struct first_binding binding;
    struct first_submission job;
    struct first_engine witness;
    struct first_stop stop;
    uint64_t ns;
    unsigned mismatch;
    bool control, sent, timely, exact, executor, stopped;
    int primary, cleanup;
};

enum first_status first_check(struct first_result *);

#ifdef CHECK3_QUALIFICATION
/*
 * Mandatory link-time dependencies. A grant consumes a durable one-use
 * permission and pins the session independently of the user process. On
 * refusal no resources transfer. End must also handle an incomplete arm
 * and must quarantine on any missing receipt, even on client loss.
 */
extern int first_npe_begin(const struct first_id *, struct first_ticket *);
extern int first_iris_bind(unsigned, unsigned, struct first_binding *);
extern int first_iris_submission(void *, struct first_submission *);
extern int first_rcs_retired(struct first_engine *);
extern int first_npe_end(const struct first_id *, struct first_stop *);
#endif

#endif
