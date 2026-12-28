/* SPDX-License-Identifier: MIT
 * Same client decisions, historical dispatcher or additional owner channel.
 * RAM only. No synthetic evidence is written to a capture path.
 */
#include <assert.h>
#include <stdio.h>
#include "check3_session.h"
#ifndef PRIOR
#include "receive.h"
static struct n150_channel ch;
static uint64_t serial;
#endif
static int test, stops;
static struct n150_check3_session s;
static struct n150_check3_frame accepted;
static int begin(void *a, const uint32_t *id, uint32_t ctx, struct n150_c3_grant *g)
{
    assert(a == &s && *id == 1 && ctx == 31);
    *g = (struct n150_c3_grant){.owner=1,.generation=7,.context=31,.domain=4,
        .console=5,.device=6,.bdf=16,.vendor=0x8086,.product=0x46d4,
        .subvendor=0x1e50,.subproduct=0x8039,.flags=N150_C3_GRANT_OK};
    return 0;
}
static int bind(void *a, uint32_t h, struct n150_c3_binding *b)
{
    assert(a==&s && h==3);
    *b=(struct n150_c3_binding){45,46,12288,4096,4096,0};
    return 0;
}
static int job(void *a, uint32_t h, struct n150_c3_job *j)
{
    assert(a==&s && h==11);
    *j=(struct n150_c3_job){19,23,27};
    return 0;
}
static int retire(void *a, struct n150_c3_job *j, struct n150_c3_engine *e)
{
    assert(a==&s);
    if (test==13) return -EIO;
    *j=(struct n150_c3_job){19,23,27};
    *e=(struct n150_c3_engine){0,0,1,N150_C3_EXEC_OK};
    return 0;
}
static int stop(void *a, struct n150_c3_stop *r)
{
    assert(a==&s && stops<2);
    if (!stops++) return -EBUSY;
    if (test==8) return -ETIMEDOUT;
    if (test==9) return -EIO;
    *r=(struct n150_c3_stop){7,test==10?8:7,N150_C3_STOP_OK,0};
    return 0;
}
static const struct n150_check3_ops ops={begin,bind,job,retire,stop};
static int send_op(unsigned op)
{
    struct n150_check3_frame m={.version=N150_C3_VERSION,.bytes=sizeof(m),
        .op=op,.id={1,2,3,4},.ctx_id=op==1?31:0,.handle=op==2?3:0,.syncobj=op==3?11:0};
    int err=n150_check3_dispatch(&s,&m,&ops,&s);
    if (!err) accepted=m;
    return err;
}
#ifndef PRIOR
static int take(void *arg, struct n150_receipt *io)
{
    int err=n150_take(arg,serial,7,io);
    return !err && test==11 ? EFAULT : err;
}
#endif
int main(void)
{
    for (test=1;test<=14;test++) {
        s=(struct n150_check3_session){0};
        stops=0;
#ifndef PRIOR
        ch=(struct n150_channel){0};
        serial=10;
        assert(!n150_open(&ch,serial,7));
#endif
        if (test==7) {
            assert(send_op(N150_C3_END)==-EPERM && !stops);
            assert(!n150_check3_close(&s,&ops,&s) && !stops);
            printf("07 no BEGIN, no delivery\n");
            continue;
        }
        assert(!send_op(1));
        if (test!=1 && test!=6) {
            assert(!send_op(2) && !send_op(3));
            assert(send_op(4)==(test==13?-EIO:0));
        }
        assert(send_op(5)==-EBUSY && s.live && stops==1);
        int rc=n150_check3_close(&s,&ops,&s);
        assert(stops==2 && s.cleanup==-EBUSY && s.primary==(test==13?-EIO:0));
        assert(rc==(test==8?-ETIMEDOUT:test==9 || test==10?-EIO:0));
#ifdef PRIOR
        /* The old client has only the DRM path. A held live session is
         * unreachable after file detachment. Never retry its mutable STOP. */
        if (!s.live) assert(send_op(5)==-EPERM && stops==2);
        printf("%02d %s, no terminal API\n",test,s.live?"HELD":"END EPERM");
#else
        if (test==6) assert(!n150_disconnect(&ch,serial++,7));
        if (test==4) assert(n150_snapshot(&ch,6,&s.last,0,0,rc)==EPERM);
        int stored=n150_snapshot(&ch,7,&s.last,s.primary,s.cleanup,rc);
        assert(stored==(test==6?EPERM:0));
        int release=rc || test==14 ? EIO : 0;
        if (!stored) assert(!n150_finish(&ch,serial,7,release));
        struct n150_receipt r;
        if (test==5) {
            struct n150_check3_frame bad=accepted;
            bad.job.fence++;
            assert(n150_receive(&bad,take,&ch,&r)==EPERM);
        }
        if (test==12) assert(n150_snapshot(&ch,7,&s.last,0,0,rc)==EPERM);
        int err=n150_receive(&accepted,take,&ch,&r);
        assert(err==(test==6?EPERM:test==11?EFAULT:0));
        if (!err) {
            assert(r.primary==-s.primary && r.first_cleanup==EBUSY);
            assert(r.stop_error==-rc && r.release_error==release);
            assert(!!r.frame.stop.flags==(!rc && !release));
        }
        printf("%02d delivery=%d primary=%d stop=%d release=%d\n",
            test,err,r.primary,r.stop_error,r.release_error);
        assert(n150_receive(&accepted,take,&ch,&r)==EPERM && stops==2);
#endif
    }
}
