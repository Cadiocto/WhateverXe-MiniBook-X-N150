/* SPDX-License-Identifier: MIT
 * Private CHECK-3 client on a pre-authorised, dedicated Mesa context.
 * No device open by path. GL names never leave the process. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "policy.h"
#include "check3_abi.h"
#include "../../tl12/stop/client.h"
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#if !defined(CHECK3_QUALIFICATION) || defined(CHECK3_SOFTWARE)
#error "CHECK3_QUALIFICATION only"
#endif

typedef int iris_probe(unsigned, unsigned, void *, int *, uint32_t *,
                       uint32_t *, uint32_t *);
#ifdef CHECK3_LINK_IRIS
extern iris_probe n150_iris_check3_v1;
#else
#include <dlfcn.h>
#endif

/* Dedicated single-thread client. The owner, its watchdog and quarantine
 * live in the driver and do not depend on TLS or a userspace destructor. */
static _Thread_local struct {
    int fd;
    dev_t node;
    pid_t pid;
    iris_probe *probe;
    unsigned program, name;
    struct first_id id;
    struct first_ticket ticket;
    struct first_binding binding;
    struct n150_check3_frame last;
    bool spent, live, failed, pending;
} client;

static iris_probe *
resolve_iris(void)
{
#ifdef CHECK3_LINK_IRIS
    return n150_iris_check3_v1;
#else
    /* Host interoperability build. Only resolve a loaded, pinned DSO.
     * Hold this reference until process exit, including through STOP. */
    void *lib = dlopen("libgallium-26.2.7.so", RTLD_NOLOAD | RTLD_NOW | RTLD_LOCAL);
    return lib ? (iris_probe *)dlsym(lib, "n150_iris_check3_v1") : NULL;
#endif
}

static bool
at(unsigned op)
{
    return client.live && client.pid == getpid() && !client.failed &&
        client.last.op == op;
}

static int
poison(int error)
{
    client.failed = true;
    return error > 0 ? error : EIO;
}

#ifdef CHECK3_CAPTURE
#include "capture.inc"
#endif

/* Compare every byte, including reserved and not-yet-produced output. Each
 * response appends one step to the previously accepted kernel record. */
static int
exchange(int fd, unsigned op, uint32_t value)
{
    struct n150_check3_frame msg = {
        .version = N150_C3_VERSION, .bytes = sizeof(msg), .op = op
    };
    struct n150_check3_frame expected = client.last;
    memcpy(msg.id, client.id.word, sizeof(msg.id));
    if (op == N150_C3_BEGIN) {
        msg.ctx_id = value;
        expected = msg;
    } else if (op == N150_C3_BIND) {
        expected.handle = msg.handle = value;
    } else if (op == N150_C3_JOB) {
        expected.syncobj = msg.syncobj = value;
    }
    expected.op = op;
    /* Never retry a state-changing ioctl after an ambiguous return. */
    int result = ioctl(fd, DRM_IOCTL_I915_N150_CHECK3, &msg);
    if (result < 0 && errno == EAGAIN && op == N150_C3_RETIRED)
        return EAGAIN;
    if (result)
        return poison(result < 0 ? errno : EIO);
    switch (op) {
    case N150_C3_BEGIN:
        if (msg.grant.flags != N150_C3_GRANT_OK)
            return poison(EPROTO);
        expected.grant = msg.grant;
        break;
    case N150_C3_BIND:
        if (msg.binding.reserved || !msg.binding.gem || !msg.binding.arm ||
            msg.binding.bytes != 12288 || msg.binding.offset != 4096 ||
            msg.binding.range != 4096)
            return poison(EPROTO);
        expected.binding = msg.binding;
        break;
    case N150_C3_JOB:
        if (!msg.job.timeline || !msg.job.seqno || !msg.job.fence)
            return poison(EPROTO);
        expected.job = msg.job;
        break;
    case N150_C3_RETIRED:
        if (msg.engine.flags != N150_C3_EXEC_OK || msg.engine.dispatches != 1 ||
            msg.engine.engine_class || msg.engine.instance)
            return poison(EPROTO);
        expected.engine = msg.engine;
        break;
    case N150_C3_END:
        if (msg.stop.flags != N150_C3_STOP_OK || msg.stop.reserved ||
            !client.ticket.generation ||
            msg.stop.idle_generation != client.ticket.generation ||
            msg.stop.drain_generation != client.ticket.generation)
            return poison(EPROTO);
        expected.stop = msg.stop;
        break;
    default:
        return poison(EINVAL);
    }
    if (memcmp(&msg, &expected, sizeof msg))
        return poison(EPROTO);
#ifdef CHECK3_CAPTURE
    capture_frame(&msg);
#endif
    client.last = msg;
    return 0;
}

int
first_npe_begin(const struct first_id *n, struct first_ticket *t)
{
    if (!n || !t || !valid_id(n))
        return EINVAL;
    if (client.spent)
        return EBUSY;
    client.spent = true;
    *t = (struct first_ticket){0};
    client.probe = resolve_iris();
    if (!client.probe)
        return ENOTSUP;
    int fd = -1;
    uint32_t ctx = 0, handle = 0, signal = 0;
    int err = client.probe(0, 0, NULL, &fd, &ctx, &handle, &signal);
    if (err)
        return poison(err);
    struct stat s;
    if (fd < 0 || !ctx || handle || signal)
        return poison(EPROTO);
    client.fd = fcntl(fd, F_DUPFD_CLOEXEC, 3);
    if (client.fd < 0)
        return poison(errno);
    if (fstat(client.fd, &s) || !S_ISCHR(s.st_mode)) {
        (void)close(client.fd);
        return poison(EPROTO);
    }
    client.node = s.st_rdev;
    client.pid = getpid();
    client.id = *n;
    client.live = true;
    /* A copyout fault or interruption can hide a completed BEGIN. */
    t->abort_required = true;
    err = exchange(client.fd, N150_C3_BEGIN, ctx);
    if (err)
        return err;
    const struct n150_c3_grant *g = &client.last.grant;
    struct first_ticket ticket = {
        .id = *n, .owner = g->owner, .generation = g->generation,
        .context = g->context, .domain = g->domain, .console = g->console,
        .device = g->device, .bdf = g->bdf, .segment = g->segment,
        .vendor = g->vendor, .product = g->product, .subvendor = g->subvendor,
        .subproduct = g->subproduct, .revision = g->revision,
        .exclusive = !!(g->flags & N150_C3_EXCLUSIVE),
        .pinned = !!(g->flags & N150_C3_PINNED),
        .authorized = !!(g->flags & N150_C3_AUTHORIZED),
        .image_ok = !!(g->flags & N150_C3_SCANOUT)
    };
    /* EGL checks this grant against its render node later. First bind
     * the grant to the actual duplicate returned by Iris. The device
     * number alone cannot replace the kernel drm_file comparison. */
    if (!valid_ticket(&ticket, n) || ticket.device != (uint64_t)client.node)
        return poison(EPROTO);
    client.ticket = *t = ticket;
    return 0;
}

/* Pin the current Iris file for BIND/JOB. A matching device number is
 * only a routing check. The kernel compares the actual drm_file to the
 * one retained at BEGIN before dispatching either operation. Using the
 * old duplicate here would hide a reopen at the original fd number.
 * Keep that duplicate for RETIRED and END even on an identity error. */
static int
iris_exchange(int offered, unsigned op, uint32_t value)
{
    struct stat s;
    if (offered < 0)
        return poison(EPROTO);
    int current = fcntl(offered, F_DUPFD_CLOEXEC, 3);
    if (current < 0)
        return poison(errno);
    int err;
    if (fstat(current, &s) || !S_ISCHR(s.st_mode) || s.st_rdev != client.node)
        err = poison(EPROTO);
    else
        err = exchange(current, op, value);
    if (close(current) && !err)
        err = poison(errno);
    return err;
}

int
first_iris_bind(unsigned p, unsigned b, struct first_binding *a)
{
    if (!p || !b || !a || !at(N150_C3_BEGIN))
        return EINVAL;
    int fd = -1;
    uint32_t ctx = 0, handle = 0, signal = 0;
    int err = client.probe(p, b, NULL, &fd, &ctx, &handle, &signal);
    if (err)
        return poison(err);
    if (ctx != client.last.ctx_id || !handle || signal)
        return poison(EPROTO);
    err = iris_exchange(fd, N150_C3_BIND, handle);
    if (err)
        return err;
    client.program = p;
    client.name = b;
    const struct n150_c3_binding *bind = &client.last.binding;
    client.binding = *a = (struct first_binding) {
        .ticket = client.ticket, .name = b, .gem = bind->gem, .arm = bind->arm,
        .bytes = bind->bytes, .offset = bind->offset, .range = bind->range
    };
    return 0;
}

int
first_iris_submission(void *sync, struct first_submission *j)
{
    if (!sync || !j || !at(N150_C3_BIND))
        return EINVAL;
    int fd = -1;
    uint32_t ctx = 0, handle = 0, signal = 0;
    int err = client.probe(client.program, client.name, sync, &fd, &ctx, &handle, &signal);
    if (err)
        return poison(err);
    if (ctx != client.last.ctx_id ||
        handle != client.last.handle || !signal)
        return poison(EPROTO);
    err = iris_exchange(fd, N150_C3_JOB, signal);
    if (err)
        return err;
    const struct n150_c3_job *job = &client.last.job;
    *j = (struct first_submission) {
        .binding = client.binding, .timeline = job->timeline,
        .seqno = job->seqno, .fence = job->fence
    };
    return 0;
}

int
first_rcs_retired(struct first_engine *e)
{
    if (!e || !at(N150_C3_JOB))
        return EINVAL;
    int err = exchange(client.fd, N150_C3_RETIRED, 0);
    if (err)
        return err;
    const struct n150_c3_job *job = &client.last.job;
    const struct n150_c3_engine *eng = &client.last.engine;
    *e = (struct first_engine) {
        .binding = client.binding, .timeline = job->timeline,
        .retired = job->seqno, .fence = job->fence,
        .engine_class = eng->engine_class, .instance = eng->instance,
        .dispatches = eng->dispatches, .iris = !!(eng->flags & N150_C3_IRIS),
        .hw_completion = !!(eng->flags & N150_C3_HARDWARE),
        .shader_verified = !!(eng->flags & N150_C3_SHADER),
        .target_written = !!(eng->flags & N150_C3_WRITE),
        .reset = !!(eng->flags & N150_C3_RESET), .fault = !!(eng->flags & N150_C3_FAULT)
    };
    return 0;
}

int
first_npe_end(const struct first_id *n, struct first_stop *s)
{
    if (!n || !s || !client.live || client.pid != getpid() ||
        memcmp(n->word, client.id.word, sizeof(n->word)))
        return EPERM;
    client.live = false;
    int err = exchange(client.fd, N150_C3_END, 0);
    client.pending = err == EBUSY && client.ticket.generation != 0;
    if (close(client.fd) && !err)
        err = errno;
    if (err)
        return err;
    const struct n150_c3_stop *stop = &client.last.stop;
    *s = (struct first_stop) {
        .ticket = client.ticket, .idle_generation = stop->idle_generation,
        .drain_generation = stop->drain_generation,
        .gt_guc_idle = !!(stop->flags & N150_C3_IDLE),
        .independent_drain = !!(stop->flags & N150_C3_DRAIN),
        .cpu_revoked = !!(stop->flags & N150_C3_REVOKED),
        .safe_to_release = !!(stop->flags & N150_C3_CONSUMED)
    };
    return 0;
}

/* END has closed the DRM duplicate. A console transport can now return the
 * last accepted frame and independent outcomes. No raw fd, session object
 * or GL name is dereferenced. A delayed reply cannot turn an aborted
 * first_check into a successful capture. */
int
first_npe_receive(const struct first_id *n, n150_reader *take, void *endpoint,
    struct n150_receipt *out)
{
    if (!out)
        return EINVAL;
    /* Match n150_receive on local rejections. Never leave a previous
     * diagnostic in a reused result slot, even after a complete TAKE. */
    if (!n || !take || !endpoint) {
        *out = (struct n150_receipt){0};
        return EINVAL;
    }
    if (!client.pending || client.live || client.pid != getpid() ||
        memcmp(n->word, client.id.word, sizeof(n->word))) {
        *out = (struct n150_receipt){0};
        return EPERM;
    }
    client.pending = false;
    int err = n150_receive(&client.last, take, endpoint, out);
    if (err == EAGAIN)
        client.pending = true;
    /* Only END returning EBUSY creates this pending read. TAKE has
     * consumed its reply even if the first cleanup is inconsistent. */
    if (!err && out->first_cleanup != EBUSY) {
        *out = (struct n150_receipt){0};
        return EPROTO;
    }
    return err;
}
