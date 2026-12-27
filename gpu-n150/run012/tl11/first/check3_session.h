/* SPDX-License-Identifier: MIT
 * Private kernel side. Include after the LKPI prologue. Serialise calls
 * under a per-file mutex. Never let callbacks re-enter this lock. The
 * device owner holds resources independently if STOP cannot finish. */
#ifndef N150_CHECK3_SESSION_H
#define N150_CHECK3_SESSION_H
#include "check3_abi.h"
#if defined(_KERNEL) || defined(__KERNEL__)
#include <linux/errno.h>
#include <linux/string.h>
#else
#include <errno.h>
#include <string.h>
#endif

/* All callbacks return zero or a negative errno. No user-provided evidence.
 * begin either refuses without a transfer, or reserves the sole operation,
 * arming an independent watchdog before it can return a grant. Stopping must
 * also work after a partial grant or bind. Revalidate file, principal, owner
 * and generation on every transition and at actual submission. */
struct n150_check3_ops {
    int (*begin)(void *, const uint32_t id[4], uint32_t ctx_id, struct n150_c3_grant *);
    int (*bind)(void *, uint32_t handle, struct n150_c3_binding *);
    int (*job)(void *, uint32_t syncobj, struct n150_c3_job *);
    /* Read the independent retirement record, including its original fence. */
    int (*retired)(void *, struct n150_c3_job *, struct n150_c3_engine *);
    int (*stop)(void *, struct n150_c3_stop *);
};
struct n150_check3_session {
    struct n150_check3_frame last;
    int primary, cleanup;
    unsigned int spent, live, failed;
};

static inline int
n150_check3_close(struct n150_check3_session *s,
    const struct n150_check3_ops *ops, void *owner_arg)
{
    struct n150_c3_stop stop = {0};
    int err;
    if (!s || !ops || !ops->stop || !owner_arg)
        return -EINVAL;
    s->spent = 1;
    if (!s->live)
        return 0;
    s->failed = 1; /* seal even when a pending STOP needs a retry */
    err = ops->stop(owner_arg, &stop);
    if (err > 0)
        err = -EIO;
    if (!err) {
        /* No second consumption, even for an inconsistent final receipt. */
        s->live = 0;
        if (stop.flags != N150_C3_STOP_OK || stop.reserved ||
            !s->last.grant.generation ||
            stop.idle_generation != s->last.grant.generation ||
            stop.drain_generation != s->last.grant.generation)
            err = -EIO;
        else
            s->last.stop = stop;
    }
    if (!s->cleanup)
        s->cleanup = err;
    return err;
}

static inline int
n150_check3_dispatch(struct n150_check3_session *s, struct n150_check3_frame *m,
    const struct n150_check3_ops *ops, void *owner_arg)
{
    const struct n150_check3_frame empty = {0};
    struct n150_check3_frame out;
    struct n150_c3_job retired = {0};
    int err;
    if (!s || !m || !ops || !owner_arg || !ops->begin || !ops->bind ||
        !ops->job || !ops->retired || !ops->stop)
        return -EINVAL;
    if (m->version != N150_C3_VERSION || m->bytes != sizeof(*m) ||
        m->reserved || m->pad || !(m->id[0] | m->id[1] | m->id[2] | m->id[3]) ||
        m->op < N150_C3_BEGIN || m->op > N150_C3_END ||
        !!m->ctx_id != (m->op == N150_C3_BEGIN) ||
        !!m->handle != (m->op == N150_C3_BIND) ||
        !!m->syncobj != (m->op == N150_C3_JOB) ||
        memcmp(&m->grant, &empty.grant, sizeof(*m) -
            __builtin_offsetof(struct n150_check3_frame, grant)))
        return -EINVAL;
    if (m->op == N150_C3_BEGIN) {
        struct n150_c3_grant *g = &m->grant;
        if (s->spent)
            return -EBUSY;
        s->spent = 1;
        err = ops->begin(owner_arg, m->id, m->ctx_id, g);
        if (err)
            return s->primary = err < 0 ? err : -EIO;
        s->live = 1;
        s->last = *m;
        if (g->owner && g->generation && g->context && g->domain &&
            g->console && g->device && !g->segment && g->bdf == 0x10 &&
            g->vendor == 0x8086 && g->product == 0x46d4 &&
            g->subvendor == 0x1e50 && g->subproduct == 0x8039 &&
            !g->revision && g->flags == N150_C3_GRANT_OK)
            return 0;
        s->primary = -EIO;
        (void)n150_check3_close(s, ops, owner_arg);
        return s->primary;
    }
    if (!s->live || memcmp(s->last.id, m->id, sizeof(m->id)))
        return -EPERM;
    if (m->op == N150_C3_END) {
        err = n150_check3_close(s, ops, owner_arg);
        if (err)
            return err;
        *m = s->last;
        m->op = N150_C3_END;
        return 0;
    }
    if (s->failed || m->op != s->last.op + 1)
        return -EPERM;
    out = s->last;
    out.op = m->op;
    if (m->op == N150_C3_BIND) {
        out.handle = m->handle;
        err = ops->bind(owner_arg, out.handle, &out.binding);
        if (!err && (!out.binding.gem || !out.binding.arm ||
            out.binding.bytes != 12288 || out.binding.offset != 4096 ||
            out.binding.range != 4096 || out.binding.reserved))
            err = -EIO;
    } else if (m->op == N150_C3_JOB) {
        out.syncobj = m->syncobj;
        err = ops->job(owner_arg, out.syncobj, &out.job);
        if (!err && (!out.job.timeline || !out.job.seqno || !out.job.fence))
            err = -EIO;
    } else {
        err = ops->retired(owner_arg, &retired, &out.engine);
        if (err == -EAGAIN)
            return err; /* No mutation, still waiting for retirement. */
        if (!err && (memcmp(&out.job, &retired, sizeof(retired)) ||
            out.engine.engine_class || out.engine.instance ||
            out.engine.dispatches != 1 || out.engine.flags != N150_C3_EXEC_OK))
            err = -EIO;
    }
    if (err) {
        s->failed = 1;
        return s->primary = err < 0 ? err : -EIO;
    }
    *m = s->last = out;
    return 0;
}
#endif
