/* SPDX-License-Identifier: MIT
 * Host-only unit tests. No GPU or publication of execution evidence.
 * Link the actual receipt functions, never replay a STOP on retrieval.
 */
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include "receive.h"

struct endpoint {
    struct n150_channel *channel;
    uint64_t serial;
    int fail;
};
static int take(void *endpoint, struct n150_receipt *io)
{
    struct endpoint *e = endpoint;
    int rc = n150_take(e->channel, e->serial, 7, io);
    return rc ? rc : e->fail;
}
struct thread {
    struct endpoint *e;
    struct n150_check3_frame *last;
    struct n150_receipt result;
    int error;
};
static void *read_one(void *arg)
{
    struct thread *t = arg;
    t->error = n150_receive(t->last, take, t->e, &t->result);
    return NULL;
}
static void run(int k)
{
    struct n150_channel q = {0};
    struct endpoint e = { &q, 1337, 0 };
    struct n150_receipt r;
    struct n150_check3_frame last = {
        .version=N150_C3_VERSION, .bytes=sizeof(last), .op=N150_C3_RETIRED,
        .ctx_id=31, .handle=41, .syncobj=42, .id={1,2,3,4},
        .grant={.owner=1,.generation=7,.context=31,.domain=2,.console=3,
            .device=4,.flags=N150_C3_GRANT_OK},
        .binding={.gem=25,.arm=78,.bytes=12288,.offset=4096,.range=4096},
        .job={11,12,13}, .engine={0,0,1,N150_C3_EXEC_OK}
    };
    assert(!n150_open(&q, e.serial, 7));
    assert(n150_open(&q, e.serial, 7) == EBUSY);
    assert(n150_receive(&last, take, &e, &r) == EAGAIN);
    if (k == 7) {
        struct n150_check3_frame empty = {0};
        assert(n150_snapshot(&q,7,&empty,0,0,0) == EINVAL);
        assert(n150_finish(&q,e.serial,7,0) == EAGAIN);
        last.op = N150_C3_BEGIN;
        last.handle = last.syncobj = 0;
        last.binding = (struct n150_c3_binding){0};
        last.job = (struct n150_c3_job){0};
        last.engine = (struct n150_c3_engine){0};
    }
    struct n150_check3_frame m = last;
    m.stop = (struct n150_c3_stop){7, k == 10 ? 6 : 7, N150_C3_STOP_OK, 0};
    if (k == 4) {
        assert(n150_snapshot(&q,6,&m,0,0,0) == EPERM);
        m.grant.generation = 6;
        assert(n150_snapshot(&q,7,&m,0,0,0) == EINVAL);
        m.grant.generation = 7;
        assert(n150_phase(&q)==N150_WAIT);
    }
    if (k == 6) {
        assert(!n150_disconnect(&q,e.serial,7));
        assert(n150_snapshot(&q,7,&m,0,0,0) == EPERM);
        assert(n150_open(&q, ++e.serial, 7) == EBUSY);
        assert(n150_receive(&last,take,&e,&r) == EPERM);
        return;
    }
    int primary = k == 13 || k == 8 ? EINVAL : 0;
    int stop = k == 8 ? ETIMEDOUT : k == 9 ? EIO : 0;
    int release = stop || k == 14 ? EIO : 0;
    assert(n150_snapshot(&q,7,&m,0,0,-EBUSY) == EINVAL);
    assert(!n150_snapshot(&q,7,&m,-primary,-EBUSY,-stop));
    assert(n150_receive(&last,take,&e,&r) == EAGAIN);
    assert(n150_finish(&q,e.serial,7,EBUSY) == EINVAL);
    assert(!n150_finish(&q,e.serial,7,release));
    if (k == 2) {
        struct thread t[2] = {{.e=&e,.last=&last},{.e=&e,.last=&last}};
        pthread_t threads[2];
        for (int j=0;j<2;j++) assert(!pthread_create(&threads[j],NULL,read_one,&t[j]));
        for (int j=0;j<2;j++) assert(!pthread_join(threads[j],NULL));
        assert((!t[0].error) + (!t[1].error) == 1);
        assert(t[t[0].error == 0].error == EPERM);
        r = t[t[0].error != 0].result;
    } else {
        if (k == 5) {
            e.serial++;
            assert(n150_receive(&last,take,&e,&r) == EPERM);
            e.serial--;
            for (size_t n=0;n<sizeof(last);n++) {
                struct n150_check3_frame bad = last;
                ((unsigned char *)&bad)[n] ^= 1;
                assert(n150_receive(&bad,take,&e,&r) == EPERM);
                assert(n150_phase(&q)==N150_READY);
            }
        }
        if (k == 11) {
            e.fail = EFAULT;
            assert(n150_receive(&last,take,&e,&r) == EFAULT && !r.frame.stop.flags);
            e.fail = 0;
            assert(n150_receive(&last,take,&e,&r) == EPERM);
            return;
        }
        if (k == 12) {
            assert(n150_snapshot(&q,7,&m,0,0,-ETIMEDOUT)==EPERM);
            assert(n150_finish(&q,e.serial,7,EIO));
        }
        assert(!n150_receive(&last,take,&e,&r));
    }
    assert(r.primary == primary && r.first_cleanup == EBUSY && r.release_error == release);
    assert(r.stop_error == (k == 10 ? EIO : stop));
    assert(!!r.frame.stop.flags == (!stop && !release && k != 10));
    assert((r.frame.op == N150_C3_RETIRED && r.frame.job.fence) == (k != 7));
    if (k == 1) {
        const struct n150_receipt saved = r, empty = {0};
        assert(n150_receive(NULL,take,&e,&r) == EINVAL && !memcmp(&r,&empty,sizeof r));
        r = saved;
        assert(n150_receive(&last,NULL,&e,&r) == EINVAL && !memcmp(&r,&empty,sizeof r));
        r = saved;
        assert(n150_receive(&last,take,NULL,&r) == EINVAL && !memcmp(&r,&empty,sizeof r));
        assert(n150_receive(&last,take,&e,NULL) == EINVAL);
        assert(n150_stop_valid(&saved.frame,7));
        r = saved;
    }
    assert(n150_receive(&last,take,&e,&r) == EPERM && !r.frame.stop.flags);
    assert(n150_phase(&q)==N150_TAKEN);
}
int main(void)
{
    for (int k=1;k<=14;k++) {
        for (int i=0;i<(k==2?128:1);i++) run(k);
        printf("%02d PASS RAM\n",k);
    }
}
