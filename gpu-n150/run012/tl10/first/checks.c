// SPDX-License-Identifier: MIT
// Pure predicate regressions. These records are never sent to any provider.
#include "policy.h"
#include <assert.h>
#include <stdio.h>
#include <errno.h>

#ifdef CHECK3_QUALIFICATION
/* Refusal-only adapters exercise unwind before any EGL call. */
static struct first_id offered;
static unsigned ended;
int first_npe_begin(const struct first_id *n, struct first_ticket *t)
{
    offered = *n;
    assert(valid_id(n));
    *t = (struct first_ticket){0};
#ifdef DENY
    return EPERM;
#else
    return 0; /* malformed grant, no owner */
#endif
}
int first_iris_bind(unsigned a, unsigned b, struct first_binding *s)
{
    (void)a; (void)b; (void)s;
    assert(0);
    return EPERM;
}
int first_iris_submission(void *s, struct first_submission *j)
{
    (void)s; (void)j;
    assert(0);
    return EPERM;
}
int first_rcs_retired(struct first_engine *e)
{
    (void)e;
    assert(0);
    return EPERM;
}
int first_npe_end(const struct first_id *n, struct first_stop *s)
{
    (void)s;
    assert(!memcmp(n->word, offered.word, sizeof n->word));
    ended++;
    return EIO;
}
int main(void)
{
    struct first_result r;
    assert(first_check(&r) == FIRST_OWNER && r.primary == FIRST_OWNER);
    assert(!r.sent && !r.stopped && !r.executor);
#ifdef DENY
    assert(!r.cleanup && !ended);
    puts("No transfer on NPE refusal.");
#else
    assert(r.cleanup == EIO && ended == 1);
    puts("Malformed grant terminated once. Both errors retained.");
#endif
    assert(first_check(&r) == FIRST_SPENT && !r.sent && !r.cleanup);
}
#else
int main(void)
{
    struct first_result r;
    assert(first_check(&r) == FIRST_DISABLED && !r.sent && !r.executor &&
        !r.stopped && !r.control);
    assert(on_time(1,FIRST_NS) && !on_time(0,FIRST_NS) && !on_time(100,99));

    const struct first_id n = {{1,3,7,9}};
    uint32_t words[FIRST_SIZE];
    for (unsigned i=0;i<FIRST_SIZE;i++)
        words[i]=seed_word(&n,i);
    assert(mismatches(&n,words) == 1);
    words[1535]^=0x9e3779b9u;
    assert(!mismatches(&n,words));
    const unsigned limits[]={0,1023,1024,1534,1535,1536,2047,2048,3071};
    for (unsigned i=0;i<sizeof limits / sizeof limits[0];++i) {
        words[limits[i]]^=1;
        assert(mismatches(&n,words)==1);
        words[limits[i]]^=1;
    }
    for (unsigned j=0;j<4;j++) {
        struct first_id other = n;
        other.word[j]++;
        assert(mismatches(&other,words) == 768);
    }

    struct first_ticket t = {
        .id=n, .owner=42, .domain=51, .generation=10, .context=3,
        .console=6, .device=24, .bdf=16, .vendor=0x8086, .product=0x46d4,
        .subvendor=0x1e50, .subproduct=0x8039, .exclusive=true,
        .pinned=true, .authorized=true, .image_ok=true
    };
    struct first_binding a = { t, 3, 5, 65, 12288, 4096, 4096 };
    const struct first_submission job = {a,4,5,21};
    const struct first_engine e = {
        .binding=a, .timeline=4, .retired=5, .fence=21,
        .dispatches=1, .iris=true, .hw_completion=true,
        .shader_verified=true, .target_written=true
    };
    const struct first_stop s = {
        .ticket=t, .idle_generation=10, .drain_generation=10,
        .gt_guc_idle=true, .independent_drain=true, .cpu_revoked=true,
        .safe_to_release=true
    };
    assert(valid_ticket(&t,&n) && valid_binding(&t,65,&a));
    assert(valid_engine(&a,&job,&e) && valid_stop(&t,&s));
    unsigned bad=0;
#define CHANGE(x) do { struct first_engine z=e; z.x; assert(!valid_engine(&a,&job,&z)); ++bad; } while (0)
#define SESSION(x) CHANGE(binding.ticket.x)
    SESSION(id.word[2]++); SESSION(owner++); SESSION(generation++);
    SESSION(context++); SESSION(domain++); SESSION(console++);
    SESSION(device++); SESSION(bdf++); SESSION(segment++);
    SESSION(vendor++); SESSION(product++); SESSION(subvendor++);
    SESSION(subproduct++); SESSION(revision++); SESSION(pinned=false);
    SESSION(exclusive=false); SESSION(authorized=false); SESSION(image_ok=false);
    CHANGE(binding.gem++); CHANGE(binding.arm++); CHANGE(binding.name++);
    CHANGE(binding.bytes++); CHANGE(binding.offset=0); CHANGE(binding.range=12288);
    CHANGE(timeline++); CHANGE(retired++); CHANGE(fence++);
#define STALE(x) do { struct first_submission j=job; j.x; assert(!valid_engine(&a,&j,&e)); ++bad; } while (0)
    STALE(timeline++); STALE(seqno++); STALE(fence++);
    STALE(binding.arm++); STALE(binding.gem++); STALE(binding.ticket.generation++);
    CHANGE(engine_class=1); CHANGE(instance++); CHANGE(dispatches++);
    CHANGE(hw_completion=false); CHANGE(iris=false); CHANGE(shader_verified=false);
    CHANGE(target_written=false); CHANGE(reset=true); CHANGE(fault=true);
#define REJECT(x) do { struct first_stop y=s; y.x; assert(!valid_stop(&t,&y)); ++bad; } while (0)
    REJECT(idle_generation++); REJECT(drain_generation--);
    REJECT(gt_guc_idle=false); REJECT(independent_drain=false);
    REJECT(cpu_revoked=false); REJECT(safe_to_release=false);
    REJECT(ticket.id.word[1]++); REJECT(ticket.owner++);
    REJECT(ticket.image_ok=false); REJECT(ticket.generation++);
    printf("Default off. Boundaries, nonce, clock, %u inconsistent records refused. Predicates only.\n",bad);
}
#endif
