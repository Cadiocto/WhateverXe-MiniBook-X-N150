/* SPDX-License-Identifier: MIT
 * Only included by the qualification provider in a capture-enabled build.
 * Persist no addresses or GL names. Never reconstruct words from the nonce.
 */
#include "capture.h"
#include <stdio.h>
#include <inttypes.h>

static _Thread_local struct {
    struct n150_check3_frame frames[N150_C3_END];
    uint32_t words[FIRST_SIZE];
    struct first_result outcome;
    pid_t pid;
    unsigned count;
    bool copied, invalid, finished, spent;
} capture;

_Static_assert(sizeof capture.frames == 1120 && sizeof capture.words == 12288,
    "CHECK-3 capture wire size");

static void
capture_frame(const struct n150_check3_frame *m)
{
    if (capture.finished || m->op != capture.count + 1 || m->op > N150_C3_END ||
        (m->op == N150_C3_END && !capture.copied)) {
        capture.invalid = true;
        return;
    }
    capture.frames[capture.count++] = *m;
}

const uint32_t *
first_capture_readback(const struct first_id *n, const uint32_t *p)
{
    if (!p || !n || !at(N150_C3_RETIRED) || capture.copied || capture.finished ||
        capture.count != N150_C3_RETIRED || memcmp(n, &client.id, sizeof *n)) {
        capture.invalid = true;
        return p;
    }
    /* The comparison and export use the same bytes from the one live map. */
    memcpy(capture.words, p, sizeof capture.words);
    capture.copied = true;
    return capture.words;
}

void
first_capture_finish(const struct first_result *r)
{
    if (capture.finished || client.live || !r || !client.spent ||
        (client.pid && client.pid != getpid())) {
        capture.invalid = true;
        return;
    }
    capture.pid = getpid();
    capture.outcome = *r;
    capture.finished = true;
}

static bool
complete_capture(const struct first_result *r)
{
    const struct n150_c3_job *j = &client.last.job;
    return !capture.invalid && !client.failed && !client.live &&
        client.pid == getpid() && capture.copied && capture.count == N150_C3_END &&
        !memcmp(&client.last, &capture.frames[N150_C3_END - 1], sizeof client.last) &&
        r->primary == FIRST_COMPUTE_ONLY && !r->control && !r->provider_error &&
        !r->cleanup && r->sent && r->stopped && r->executor && r->exact &&
        r->timely && r->ns && r->ns < FIRST_NS && !r->mismatch &&
        valid_ticket(&client.ticket, &r->id) &&
        valid_binding(&client.ticket, client.name, &r->binding) &&
        r->binding.gem == client.binding.gem && r->binding.arm == client.binding.arm &&
        r->job.timeline == j->timeline && r->job.seqno == j->seqno &&
        r->job.fence == j->fence && valid_engine(&r->binding, &r->job, &r->witness) &&
        valid_stop(&client.ticket, &r->stop) && !mismatches(&r->id, capture.words);
}

static int
capture_file(int d, const char *name, const void *buf, size_t n)
{
    int fd = openat(d, name, O_WRONLY | O_CLOEXEC | O_NOFOLLOW | O_EXCL | O_CREAT, 0600);
    if (fd < 0)
        return errno;
    int err = 0;
    const unsigned char *p = buf;
    while (n) {
        ssize_t w = write(fd, p, n);
        if (w < 0 && errno == EINTR)
            continue;
        if (w <= 0) {
            err = w ? errno : EIO;
            break;
        }
        p += w;
        n -= (size_t)w;
    }
    if (!err && fsync(fd))
        err = errno;
    if (close(fd) && !err)
        err = errno;
    return err;
}

int
first_capture_save(int parent)
{
    const struct first_result *r = &capture.outcome;
    if (!capture.finished || capture.spent || capture.pid != getpid())
        return EPERM;
    capture.spent = true;
    struct stat st;
    if (fstat(parent, &st))
        return errno;
    if (!S_ISDIR(st.st_mode) || st.st_uid != geteuid() || (st.st_mode & 0077))
        return EPERM;
    if (mkdirat(parent, "check3", 0700))
        return errno;
    int d = openat(parent, "check3", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (d < 0)
        return errno;
    int err = 0;
    char line[320];
    bool complete = complete_capture(r);
    int rc = r->primary == FIRST_COMPUTE_ONLY && r->cleanup ? FIRST_STOP : r->primary;
    int n = snprintf(line, sizeof line, "primary=%d provider=%d cleanup=%d complete=%d\n",
        r->primary, r->provider_error, r->cleanup, complete);
    if (n <= 0 || (size_t)n >= sizeof line)
        err = EOVERFLOW;
    if (!err)
        err = capture_file(d, "status.txt", line, (size_t)n);
    if (!err && rc == FIRST_COMPUTE_ONLY && !complete)
        err = EPROTO;
    if (!err && complete)
        err = capture_file(d, "frames.bin", capture.frames, sizeof capture.frames);
    if (!err && complete)
        err = capture_file(d, "words.bin", capture.words, sizeof capture.words);
    /* Publish the summary last. An interrupted write cannot become a
     * complete positive result. No failed attempt is recycled. */
    if (!err) {
        n = snprintf(line, sizeof line, "TL11 id=%08" PRIx32 "%08" PRIx32
            "%08" PRIx32 "%08" PRIx32 " rc=%d elapsed_ns=%" PRIu64
            " mismatch=%u exact=%d executor=%d stop=%d cleanup=%d\n",
            r->id.word[0],r->id.word[1],r->id.word[2],r->id.word[3],
            rc,r->ns,r->mismatch,r->exact,r->executor,r->stopped,r->cleanup);
        if (n <= 0 || (size_t)n >= sizeof line)
            err = EOVERFLOW;
        else
            err = capture_file(d, "result.tmp", line, (size_t)n);
    }
    if (!err && linkat(d, "result.tmp", d, "result.txt", 0))
        err = errno;
    if (!err && unlinkat(d, "result.tmp", 0))
        err = errno;
    if (close(d) && !err)
        err = errno;
    return err;
}
