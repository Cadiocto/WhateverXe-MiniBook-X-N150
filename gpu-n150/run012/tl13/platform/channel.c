/* SPDX-License-Identifier: MIT
 * Fork and a private socketpair separate the real client API from the
 * production snapshot/receipt functions. PCI, DRM, timers and job data
 * are fixtures. This binary must never be linked into the guest driver.
 */
#define _GNU_SOURCE
#include "fixture.inc"
#include "channel.h"
#include <sys/wait.h>

struct device { int release; };
struct drm_device { struct device *dev; };
struct lkpi_pdev {
    struct lkpi_npe_stage *lp_stage;
    int lp_removed, lp_busy_thread, lp_cmd_thread, lp_pdev;
    uint64_t lp_idle_done, lp_drain_done;
};
struct lkpi_npe_stage {
    struct n150_channel terminal;
    struct lkpi_pdev *lp;
    struct drm_device *drm;
    struct { void *dip; } pending;
    const void *console;
    unsigned submit_gate, state, visited, removing, reported, remove_error, bus;
    unsigned timer_expired;
    uint64_t gen;
};
enum { LKPI_ACTIVE, LKPI_SPENT, LKPI_HELD, curthread=17, lkpi_pci_dev_release=31 };
static struct device device = { lkpi_pci_dev_release };
static struct drm_device drm = { &device };
static struct lkpi_npe_stage stage;
static struct lkpi_pdev lp = { .lp_stage=&stage };
static int console;
#define servicing_interrupt() 0
static const void *ddi_get_driver_private(void *dip) { assert(dip == &device); return &console; }
#define lkpi_npe_bound(q,p) ((q)->lp == (p))
#define lkpi_pci_io_closed(d) (*(d) == 1)
static struct lkpi_pdev *to_pci_dev(struct device *d) { assert(d == &device); return &lp; }
#define lkpi_pdev(d) (d)
int
#include "receipt.inc"
int
#include "snapshot.inc"

static void transfer(int f, void *p, size_t n, int sendit)
{
    unsigned char *a = p;
    while (n) {
        ssize_t r = sendit ? send(f,a,n,MSG_NOSIGNAL) : recv(f,a,n,0);
        if (r < 0 && errno == EINTR) continue;
        assert(r > 0);
        a += r;
        n -= (size_t)r;
    }
}
static int take(struct n150_receipt *data, uint64_t serial)
{
    return lkpi_npe_receipt_v1(&stage,&console,N150_TAKE,serial,data,sizeof *data);
}
static void owner(int f, const char *kind)
{
    struct n150_receipt io;
    struct c3_reply fail = { .status=EAGAIN };
    transfer(f,&io,sizeof io,0);
    assert(!strcmp(kind,"cancel") ? io.frame.op == N150_C3_BEGIN :
        io.frame.op == N150_C3_RETIRED);
    assert(take(&io,41)==EAGAIN);
    transfer(f,&fail,sizeof fail,1);
    transfer(f,&io,sizeof io,0);
    int status=0;
    assert(lkpi_npe_receipt_v1(&stage,&console,N150_FINISH,41,&status,sizeof status)==EBUSY);
    stage.removing=1;
    lp.lp_busy_thread=lp.lp_cmd_thread=curthread;
    assert(!n150_check3_close(&s,&ops,&marker) && stops==2 && !s.live);
    if (!strcmp(kind,"timeout"))
        assert(!lkpi_npe_receipt_v1(&stage,&console,5,41,NULL,0));
    if (!strcmp(kind,"disconnect"))
        assert(!lkpi_npe_receipt_v1(&stage,&console,4,41,NULL,0));
    int snap=lkpi_npe_snapshot_v1(&drm,&s.last,s.primary,s.cleanup,0);
    assert(snap==(!strcmp(kind,"disconnect") ? -EPERM : 0));
    assert(lkpi_npe_snapshot_v1(&drm,&s.last,s.primary,s.cleanup,0)==-EPERM);
    assert(take(&io,41)==(!strcmp(kind,"disconnect") ? EPERM : EAGAIN));
    stage.reported=1;
    stage.removing=0;
    stage.state=LKPI_SPENT;
    lp.lp_removed=1;
    lp.lp_pdev=1;
    lp.lp_busy_thread=lp.lp_cmd_thread=0;
    lp.lp_idle_done=12-!strcmp(kind,"idle");
    lp.lp_drain_done=12-!strcmp(kind,"drain");
    if (!strcmp(kind,"missing")) stage.reported=0;
    int rc=lkpi_npe_receipt_v1(&stage,&console,N150_FINISH,41,&status,sizeof status);
    assert(rc==(!strcmp(kind,"disconnect") ? EPERM : 0));
    assert(take(&io,42)==EPERM);
    struct n150_receipt changed=io;
    changed.frame.id[2]++;
    assert(take(&changed,41)==EPERM);
    struct c3_reply reply = { .status=take(&io,41) };
    assert(reply.status==(!strcmp(kind,"disconnect") ? EPERM : 0));
    if (!reply.status) reply.result=io;
    assert(take(&io,41)==EPERM);
    if (!strcmp(kind,"early_eof")) return;
    if (!strcmp(kind,"stale")) reply.result.frame.grant.generation++;
    if (!strcmp(kind,"job")) reply.result.frame.job.fence++;
    if (!strcmp(kind,"reserved")) reply.reserved=1;
    if (!strcmp(kind,"status")) reply.status=4096;
    if (!strcmp(kind,"retry_data")) reply.status=EAGAIN;
    transfer(f,&reply,1,1);
    transfer(f,(char *)&reply+1,sizeof reply-1-!strcmp(kind,"short"),1);
    if (!strcmp(kind,"extra")) transfer(f,&reply,1,1);
    if (!strcmp(kind,"no_eof")) usleep(300000);
}
static void reap(pid_t pid)
{
    int result;
    assert(waitpid(pid,&result,0)==pid && WIFEXITED(result) && !WEXITSTATUS(result));
}
int main(int argc, char **argv)
{
    assert(argc==2);
    const char *kind=argv[1];
    test="busy";
    fd=open("/dev/null",O_RDWR);
    assert(fd>=0);
    int pair[2];
    assert(!socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,pair));
    struct c3_endpoint e={ .fd=-1 };
    assert(c3_attach(&e,fd,5000)==EINVAL && e.fd==-1);
    assert(!c3_attach(&e,pair[0],!strcmp(kind,"no_eof") ? 100 : 3000));
    assert(!close(pair[0]));
    stage=(struct lkpi_npe_stage){ .console=&console, .lp=&lp, .drm=&drm,
        .pending={ &device }, .gen=12, .state=LKPI_ACTIVE };
    assert(!lkpi_npe_receipt_v1(&stage,&console,N150_OPEN,41,NULL,0));
    struct first_ticket t;
    struct first_binding b;
    struct first_submission j;
    struct first_engine eng;
    struct first_stop final;
    struct n150_receipt result;
    const struct n150_receipt empty = {0};
    assert(!first_npe_begin(&id,&t));
    if (strcmp(kind,"cancel")) {
        assert(!first_iris_bind(19,56,&b));
        assert(!first_iris_submission(&marker,&j));
        assert(!first_rcs_retired(&eng));
    }
    assert(first_npe_end(&id,&final)==EBUSY && s.live && s.cleanup==-EBUSY);
    assert(first_npe_end(&id,&final)==EPERM && stops==1);
    if (!strcmp(kind,"fork")) {
        pid_t extra=fork();
        assert(extra>=0);
        if (!extra) {
            memset(&result, 0x5a, sizeof result);
            assert(first_npe_receive(&id,c3_read_once,&e,&result)==EPERM);
            assert(!memcmp(&result,&empty,sizeof result));
            assert(c3_read_once(&e,&result)==EPERM);
            _exit(0);
        }
        reap(extra);
    }
    if (!strcmp(kind,"wrong")) {
        struct first_id other = id;
        other.word[2]++;
        memset(&result, 0x5a, sizeof result);
        assert(first_npe_receive(&other,c3_read_once,&e,&result)==EPERM);
        assert(!memcmp(&result,&empty,sizeof result));
    }
    if (!strcmp(kind,"reopen") || !strcmp(kind,"deadline")) {
        if (!strcmp(kind,"reopen")) assert(dup2(fd,e.fd)==e.fd);
        else e.deadline=c3_millis();
        assert(first_npe_receive(&id,c3_read_once,&e,&result)==
            (!strcmp(kind,"reopen") ? EPERM : ETIMEDOUT));
        if (e.fd>=0) assert(!close(e.fd));
        close(pair[1]);
    } else {
        pid_t child=fork();
        assert(child>=0);
        if (!child) {
            close(e.fd);
            owner(pair[1],kind);
            close(pair[1]);
            _exit(0);
        }
        close(pair[1]);
        assert(first_npe_receive(&id,c3_read_once,&e,&result)==EAGAIN);
        int rc=first_npe_receive(&id,c3_read_once,&e,&result);
        if (!strcmp(kind,"good") || !strcmp(kind,"wrong") ||
            !strcmp(kind,"fork") || !strcmp(kind,"cancel")) {
            assert(!rc && !result.primary && result.first_cleanup==EBUSY &&
                !result.release_error && !result.stop_error && n150_stop_valid(&result.frame,12));
            assert(!strcmp(kind,"cancel") ? !result.frame.job.fence : result.frame.job.fence==776);
        } else if (!strcmp(kind,"timeout") || !strcmp(kind,"idle") ||
                   !strcmp(kind,"drain") || !strcmp(kind,"missing")) {
            assert(!rc && !result.frame.stop.flags && result.release_error==
                (!strcmp(kind,"timeout") ? ETIMEDOUT : EIO));
        } else {
            assert(rc==(!strcmp(kind,"disconnect") ? EPERM :
                !strcmp(kind,"no_eof") ? ETIMEDOUT : EPROTO));
            assert(!result.frame.stop.flags);
        }
        assert(e.fd==-1);
        reap(child);
    }
    /* In "good", result still has the valid stop from the first TAKE. */
    assert(first_npe_receive(&id,c3_read_once,&e,&result)==EPERM);
    assert(!memcmp(&result,&empty,sizeof result));
    memset(&result, 0x5a, sizeof result);
    assert(first_npe_receive(&id,NULL,&e,&result)==EINVAL);
    assert(!memcmp(&result,&empty,sizeof result));
    close(fd);
    printf("PASS Linux stream %s, END once, simulated GPU\n", kind);
    return 0;
}
