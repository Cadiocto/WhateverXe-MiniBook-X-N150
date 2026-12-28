/* SPDX-License-Identifier: MIT
 * Terminal response owned by the independent console. Only values cross
 * remove. No drm_file, i915, GEM, context or callback is retained here.
 */
#ifndef N150_RECEIPT_H
#define N150_RECEIPT_H
#include "check3_abi.h"

struct n150_receipt {
    struct n150_check3_frame frame;
    int32_t primary, first_cleanup, stop_error, release_error;
};
_Static_assert(sizeof(struct n150_receipt) == 240, "terminal response");

enum { N150_OPEN = 1, N150_FINISH, N150_TAKE, N150_DISCONNECT };
enum { N150_UNUSED, N150_OPENING, N150_WAIT, N150_WRITING, N150_STAGED,
       N150_SEALING, N150_READY, N150_TAKEN, N150_CLOSED };

struct n150_channel {
    unsigned phase;
    uint64_t serial, generation;
    struct n150_receipt reply;
};

/* The trusted console keeps the stage pinned through every call. serial
 * comes from its original open instance, never an ioctl argument or fd
 * number. The channel cannot be recycled, including after disconnect. */
static inline unsigned
n150_phase(const struct n150_channel *q)
{
    return __atomic_load_n(&q->phase, __ATOMIC_ACQUIRE);
}

static inline int
n150_move(struct n150_channel *q, unsigned from, unsigned to)
{
    return __atomic_compare_exchange_n(&q->phase, &from, to, 0,
        __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE);
}

static inline int
n150_open(struct n150_channel *q, uint64_t serial, uint64_t generation)
{
    if (!serial || !generation)
        return EINVAL;
    if (!n150_move(q, N150_UNUSED, N150_OPENING))
        return EBUSY;
    q->serial = serial;
    q->generation = generation;
    __atomic_store_n(&q->phase, N150_WAIT, __ATOMIC_RELEASE);
    return 0;
}

static inline int
n150_peer(const struct n150_channel *q, uint64_t serial, uint64_t generation)
{
    unsigned state = n150_phase(q);
    return state >= N150_WAIT && state < N150_TAKEN && serial &&
        serial == q->serial && generation == q->generation;
}

static inline int
n150_disconnect(struct n150_channel *q, uint64_t serial, uint64_t generation)
{
    if (!n150_peer(q, serial, generation))
        return EPERM;
    for (;;) {
        unsigned state = n150_phase(q);
        if (state >= N150_TAKEN)
            return EPERM;
        if (n150_move(q, state, N150_CLOSED))
            return 0;
    }
}

static inline int
n150_stop_valid(const struct n150_check3_frame *m, uint64_t gen)
{
    return gen && m->stop.flags == N150_C3_STOP_OK && !m->stop.reserved &&
        m->stop.idle_generation == gen && m->stop.drain_generation == gen;
}

/* Called under the session lock, inside the reserved PCI remove. The
 * immutable record is unreadable until the outer owner commits release.
 * This operation may fail without preventing the real hardware stop. */
static inline int
n150_snapshot(struct n150_channel *q, uint64_t generation,
    const struct n150_check3_frame *m, int primary, int cleanup, int stop)
{
    if (n150_phase(q) != N150_WAIT || q->generation != generation)
        return EPERM;
    if (!m || m->version != N150_C3_VERSION || m->bytes != sizeof(*m) ||
        m->op < N150_C3_BEGIN || m->op >= N150_C3_END ||
        m->reserved || m->pad || !m->ctx_id ||
        !(m->id[0] | m->id[1] | m->id[2] | m->id[3]) ||
        !m->grant.owner || !m->grant.context || m->grant.generation != generation ||
        m->grant.flags != N150_C3_GRANT_OK || primary > 0 || primary < -4095 ||
        cleanup > 0 || cleanup < -4095 || stop > 0 || stop < -4095 || stop == -EBUSY)
        return EINVAL;
    if (!n150_move(q, N150_WAIT, N150_WRITING))
        return EPERM;
    struct n150_receipt *r = &q->reply;
    r->frame = *m;
    r->primary = -primary;
    r->first_cleanup = -cleanup;
    r->stop_error = stop ? -stop : n150_stop_valid(m, generation) ? 0 : EIO;
    if (r->stop_error)
        r->frame.stop = (struct n150_c3_stop){0};
    return n150_move(q, N150_WRITING, N150_STAGED) ? 0 : EPERM;
}

static inline int
n150_finish(struct n150_channel *q, uint64_t serial, uint64_t gen, int release)
{
    if (!n150_peer(q, serial, gen))
        return EPERM;
    if (release < 0 || release > 4095 || release == EBUSY)
        return EINVAL;
    if (!n150_move(q, N150_STAGED, N150_SEALING))
        return EAGAIN;
    q->reply.release_error = release;
    if (release)
        q->reply.frame.stop = (struct n150_c3_stop){0};
    return n150_move(q, N150_SEALING, N150_READY) ? 0 : EPERM;
}

/* The illumos DDI provides bcmp for byte equality. Do not import
 * libc memcmp in a kernel module. Both paths use the full byte count. */
static inline int
n150_different(const void *a, const void *b, size_t count)
{
#if defined(_KERNEL) && defined(__illumos__)
    return bcmp(a, b, count) != 0;
#else
    return memcmp(a, b, count) != 0;
#endif
}

/* Match the entire last accepted frame, including binding and fence. An
 * unrelated reader cannot consume a result. The transfer commits once,
 * before copyout. A copyout failure is terminal, never a successful read. */
static inline int
n150_take(struct n150_channel *q, uint64_t serial, uint64_t gen,
    struct n150_receipt *io)
{
    if (!io || !n150_peer(q, serial, gen))
        return EPERM;
    unsigned phase = n150_phase(q);
    if (phase != N150_READY)
        return phase >= N150_TAKEN ? EPERM : EAGAIN;
    const struct n150_c3_stop zero = {0};
    if (n150_different(&io->frame, &q->reply.frame,
        __builtin_offsetof(struct n150_check3_frame, stop)) ||
        n150_different(&io->frame.stop, &zero, sizeof(zero)) ||
        io->primary || io->first_cleanup || io->stop_error || io->release_error)
        return EPERM;
    if (!n150_move(q, N150_READY, N150_TAKEN))
        return EPERM;
    *io = q->reply;
    return 0;
}
#endif
