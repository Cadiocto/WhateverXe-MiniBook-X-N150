/* SPDX-License-Identifier: MIT
 * CPU-only ABI fixture. No EGL context, no graphics device, no evidence of
 * GPU completion. Never linked into the qualification library. */
#include "policy.h"
#include "check3_session.h"
#include <assert.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/wait.h>
#if !defined(CHECK3_FIXTURE) || defined(NDEBUG)
#error isolated CPU fixture only
#endif

#include "../../tl12/stop/client.h"
static struct n150_channel channel;
static int reply_cleanup = EBUSY;
static int take(void *endpoint, struct n150_receipt *io)
{
    assert(endpoint == &channel);
    int rc = n150_take(endpoint, 41, 12, io);
    if (!rc) {
        assert(io->first_cleanup == EBUSY);
        /* Change the delivered copy only, after the one owner TAKE. */
        io->first_cleanup = reply_cleanup;
    }
    return rc;
}

static const struct first_id id = {{31, 33, 37, 39}};
static unsigned calls[6], stops;
static int fd, marker;
static struct n150_check3_session s;
static const char *test;
#define IS(name) (!strcmp(test, name))

static int begin(void *owner, const uint32_t nonce[4], uint32_t ctx, struct n150_c3_grant *g)
{
    assert(owner == &marker && (nonce[0] | nonce[1] | nonce[2] | nonce[3]) && ctx == 88);
    if (IS("refusal"))
        return -EPERM;
    struct stat attr;
    assert(!fstat(fd, &attr) && S_ISCHR(attr.st_mode) && attr.st_rdev);
    *g = (struct n150_c3_grant){
        .owner = 95, .generation = 12, .context = 44, .domain = 30,
        .console = 55,
        .device = (uint64_t)attr.st_rdev ^ (IS("bad-node") ? UINT64_C(0x100000000) : 0),
        .bdf = 0x10, .vendor = 0x8086,
        .product = 0x46d4, .subvendor = 0x1e50, .subproduct = 0x8039,
        .flags = N150_C3_GRANT_OK, .revision = IS("revision")
    };
    return 0;
}
static int bind_gem(void *owner, uint32_t handle, struct n150_c3_binding *b)
{
    assert(owner == &marker && handle == 97);
    *b = (struct n150_c3_binding){
        .gem = 333, .arm = 120, .bytes = IS("slab") ? 16384 : 12288,
        .offset = 4096, .range = 4096
    };
    return 0;
}
static int job(void *owner, uint32_t syncobj, struct n150_c3_job *j)
{
    assert(owner == &marker && syncobj == 718);
    *j = (struct n150_c3_job){113, 118, IS("nofence") ? 0 : 776};
    return 0;
}
static int witness(void *owner, struct n150_c3_job *j, struct n150_c3_engine *e)
{
    assert(owner == &marker);
    if (IS("early") && calls[N150_C3_RETIRED] == 1)
        return -EAGAIN;
    *j = (struct n150_c3_job){113, IS("stale") ? 117 : 118, 776};
    *e = (struct n150_c3_engine){
        .instance = IS("rcs1"), .dispatches = IS("repeat") ? 2 : 1,
        .flags = N150_C3_EXEC_OK | (IS("reset") ? N150_C3_RESET : 0)
    };
    return 0;
}
static int stop(void *owner, struct n150_c3_stop *t)
{
    assert(owner == &marker);
    ++stops;
    if (IS("busy") && stops == 1)
        return -EBUSY;
    *t = (struct n150_c3_stop){
        .idle_generation = 12, .drain_generation = IS("drain") ? 11 : 12,
        .flags = N150_C3_STOP_OK
    };
    return 0;
}
static const struct n150_check3_ops ops = {begin, bind_gem, job, witness, stop};

int n150_iris_check3_v1(unsigned program, unsigned name, void *sync,
    int *out, uint32_t *ctx, uint32_t *handle, uint32_t *signal)
{
    assert((!program && !name && !sync) || (program == 19 && name == 56));
    *out = fd;
    *ctx = program && IS("context") ? 87 : 88;
    *handle = name ? (sync && IS("othergem") ? 98 : 97) : 0;
    *signal = sync ? 718 : 0;
    return 0;
}

int __wrap_ioctl(int descriptor, unsigned long command, ...)
{
    assert(descriptor != fd && fcntl(descriptor, F_GETFD) == FD_CLOEXEC);
    assert(command == DRM_IOCTL_I915_N150_CHECK3);
    va_list ap;
    va_start(ap, command);
    struct n150_check3_frame *m = va_arg(ap, struct n150_check3_frame *);
    va_end(ap);
    assert(m->op >= 1 && m->op <= 5);
    ++calls[m->op];
    /* Every output byte is untrusted on input. No side effects on reject. */
    for (size_t i = 48; i < sizeof *m; i++) {
        struct n150_check3_frame bad = *m;
        struct n150_check3_session saved = s;
        ((unsigned char *)&bad)[i] = 1;
        assert(n150_check3_dispatch(&s, &bad, &ops, &marker) == -EINVAL);
        assert(!memcmp(&s, &saved, sizeof(s)));
    }
    int err = n150_check3_dispatch(&s, m, &ops, &marker);
    if (!err && m->op == N150_C3_BEGIN && IS("copyout"))
        err = -EFAULT;
    if (!err && m->op == N150_C3_JOB && IS("swap"))
        ++m->binding.arm;
    if (err) {
        errno = -err;
        return -1;
    }
    return 0;
}

#ifdef CHECK3_CAPTURE
#include "capture_test.inc"
#endif

int main(int argc, char **argv)
{
    assert(argc == 2);
    test = argv[1];
    if (IS("busy-zero") || IS("busy-io")) {
        reply_cleanup = IS("busy-zero") ? 0 : EIO;
        test = "busy";
    }
    fd = open("/dev/null", O_RDWR);
    assert(fd >= 0);
    if (IS("busy")) assert(!n150_open(&channel, 41, 12));
    if (IS("bad-node")) {
        struct first_ticket t = {0};
        struct first_stop final = {0};
        int ret = first_npe_begin(&id, &t);
#ifdef PRIOR_NODE
        assert(!ret && valid_ticket(&t, &id));
        assert(!first_npe_end(&id, &final));
        puts("prior BEGIN accepted mismatched device");
#else
        assert(ret == EPROTO && t.abort_required && !valid_ticket(&t, &id));
        assert(first_npe_end(&id, &final) == EPROTO);
        puts("BEGIN rejected mismatched device, unpublished ticket, single END");
#endif
        assert(!s.live && stops == 1 && calls[N150_C3_BEGIN] == 1 &&
            !calls[N150_C3_BIND] && !calls[N150_C3_JOB] && calls[N150_C3_END] == 1);
        assert(first_npe_end(&id, &final) == EPERM);
        assert(!close(fd));
        return 0;
    }
    if (IS("copyout")) {
        struct first_result result;
        assert(first_check(&result) == FIRST_OWNER && result.provider_error == EFAULT);
        assert(result.cleanup == EPROTO && !result.sent && !result.stopped);
        assert(!s.live && stops == 1 && calls[N150_C3_END] == 1);
    } else {
        struct first_ticket t = {0};
        struct first_binding b = {0};
        struct first_submission j = {0};
        struct first_engine e = {0};
        struct first_stop final = {0};
        int ret = first_npe_begin(&id, &t);
        if (IS("refusal") || IS("revision")) {
            assert(ret == (IS("refusal") ? EPERM : EIO));
            assert(!s.live && s.spent && stops == (unsigned)IS("revision"));
            assert(first_npe_end(&id, &final) == EPERM);
            goto done;
        }
        assert(!ret && valid_ticket(&t, &id));
        assert(first_npe_begin(&id, &t) == EBUSY);
        assert(first_rcs_retired(&e) == EINVAL);
        if (IS("fork-node")) {
            pid_t child = fork();
            assert(child >= 0);
            if (!child) {
                assert(first_npe_begin(&id, &t) == EBUSY);
                assert(first_iris_bind(19, 56, &b) == EINVAL);
                assert(first_npe_end(&id, &final) == EPERM);
                assert(!calls[N150_C3_BIND] && !calls[N150_C3_END]);
                _exit(0);
            }
            int status;
            assert(waitpid(child, &status, 0) == child && WIFEXITED(status) && !WEXITSTATUS(status));
            assert(!first_npe_end(&id, &final) && stops == 1 && !s.live);
            assert(!close(fd));
            puts("fork child denied, parent ended once");
            return 0;
        }
        struct first_id wrong = id;
        wrong.word[3]++;
        assert(first_npe_end(&wrong, &final) == EPERM && !stops);
        if (IS("close")) {
            assert(!n150_check3_close(&s, &ops, &marker));
            assert(first_npe_end(&id, &final) == EPERM);
            assert(stops == 1);
            goto done;
        }
        ret = first_iris_bind(19, 56, &b);
        if (IS("context") || IS("slab")) {
            assert(ret == (IS("context") ? EPROTO : EIO));
            goto end;
        }
        assert(!ret && valid_binding(&t, 56, &b));
        ret = first_iris_submission(&marker, &j);
        if (IS("othergem") || IS("nofence") || IS("swap")) {
            assert(ret == (IS("nofence") ? EIO : EPROTO));
            goto end;
        }
        assert(!ret && valid_submission(&b, &j));
        ret = first_rcs_retired(&e);
        if (IS("early")) {
            assert(ret == EAGAIN && !s.failed && !s.primary);
            ret = first_rcs_retired(&e);
        }
        if (IS("reset") || IS("rcs1") || IS("repeat") || IS("stale")) {
            assert(ret == EIO && s.failed && s.primary == -EIO);
            assert(first_rcs_retired(&e) == EINVAL);
        } else {
            assert(!ret && valid_engine(&b, &j, &e));
#ifdef CHECK3_CAPTURE
            if (!IS("missing"))
                capture_data();
#endif
        }
end:
        ret = first_npe_end(&id, &final);
#ifdef CHECK3_CAPTURE
        capture_outcome(&b, &j, &e, &final, ret);
#endif
        assert(stops == 1 && first_npe_end(&id, &final) == EPERM);
        if (IS("busy")) {
            assert(ret == EBUSY && s.live && s.failed && s.cleanup == -EBUSY);
            assert(!n150_check3_close(&s, &ops, &marker) && stops == 2);
            assert(s.cleanup == -EBUSY);
            struct n150_receipt r;
            assert(!n150_snapshot(&channel, 12, &s.last, s.primary, s.cleanup, 0));
            assert(first_npe_receive(&id, take, &channel, &r) == EAGAIN);
            assert(!n150_finish(&channel, 41, 12, 0));
            assert(first_npe_receive(&wrong, take, &channel, &r) == EPERM);
            int rc = first_npe_receive(&id, take, &channel, &r);
            assert(n150_phase(&channel) == N150_TAKEN);
            assert(channel.reply.first_cleanup == EBUSY);
            if (reply_cleanup == EBUSY) {
                assert(!rc && r.frame.op == N150_C3_RETIRED && r.frame.job.fence == 776);
                assert(r.first_cleanup == EBUSY && !r.primary && !r.stop_error &&
                    !r.release_error && n150_stop_valid(&r.frame, 12));
            } else {
#ifdef PRIOR_CLEANUP
                assert(!rc && r.first_cleanup == reply_cleanup && n150_stop_valid(&r.frame, 12));
                printf("prior END EBUSY, TAKE accepted cleanup=%d\n", reply_cleanup);
#else
                const struct n150_receipt empty = {0};
                assert(rc == EPROTO && !memcmp(&r, &empty, sizeof r));
                printf("END EBUSY, TAKE rejected cleanup=%d, slot cleared\n", reply_cleanup);
#endif
            }
            assert(first_npe_receive(&id, take, &channel, &r) == EPERM);
            assert(calls[N150_C3_END] == 1 && stops == 2);
        } else if (IS("drain") || IS("swap")) {
            assert(ret == (IS("drain") ? EIO : EPROTO));
        } else {
            assert(!ret && valid_stop(&t, &final));
        }
        assert(!s.live && !n150_check3_close(&s, &ops, &marker));
        assert(stops == (IS("busy") ? 2u : 1u));
    }
done:
#ifdef CHECK3_CAPTURE
    save_fixture();
#endif
    assert(!close(fd));
    printf("CPU CHECK-3 transport %s PASS\n", test);
    return 0;
}
