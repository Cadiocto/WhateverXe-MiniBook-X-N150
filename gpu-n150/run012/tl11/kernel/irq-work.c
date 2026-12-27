/* SPDX-License-Identifier: MIT
 * Linux CPU fixture for the actual staged i915 irq_work callback.
 * Each attached list here holds at most one element. The two detached
 * notifications can race STOP from inside the first callback. */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define __illumos__ 1
typedef unsigned ktime_t;
struct irq_work { int ignored; };
struct drm_i915_private { bool closed; int active, enters, exits; };
struct llist_node { struct llist_node *next; };
struct list_head { void *first; };
struct i915_request;
struct scheduler { void (*retire_inflight_request_prio)(struct i915_request *); };
struct engine { struct scheduler *sched_engine; };
struct intel_context { struct list_head signals; };
struct intel_breadcrumbs {
	struct irq_work irq_work;
	struct drm_i915_private *i915n_device;
	struct llist_node *signaled_requests;
	struct list_head signalers;
	int signaler_active, irq_armed, active;
};
struct i915_request {
	struct engine *engine;
	struct llist_node signal_node;
	int refs, signaled, lock;
};
static struct drm_i915_private d;
static unsigned reads, notices, arms, drops;
static bool close_in_notify, close_on_detach, unguarded;
static void check_ticket(void) { if (d.active != 1) unguarded = true; }
static bool i915n_submission_enter(struct drm_i915_private *dev)
{
	assert(dev == &d);
	if (d.closed) return false;
	d.enters++;
	d.active++;
	return true;
}
static void i915n_submission_exit(struct drm_i915_private *dev)
{
	assert(dev == &d && d.active == 1);
	d.active--;
	d.exits++;
}
static struct llist_node *take(struct llist_node **list)
{
	struct llist_node *p = *list;
	check_ticket();
	*list = NULL;
	if (close_on_detach) d.closed = true;
	return p;
}
static void notify(void)
{
	check_ticket();
	notices++;
	if (close_in_notify) d.closed = true;
}
static bool complete(struct i915_request *rq)
{
	assert(rq && !d.closed);
	check_ticket();
	reads++;
	return rq->signaled;
}
#define container_of(p,t,m) ((t *)((char *)(p) - offsetof(t,m)))
#define ktime_get() 123
#define i915n_memory_closed(dev) ((dev)->closed)
#define unlikely(x) (x)
#define llist_empty(p) (!*(p))
#define llist_del_all take
#define READ_ONCE(v) (v)
#define list_empty(p) (!(p)->first)
#define intel_breadcrumbs_arm_irq(b) (check_ticket(), (b)->irq_armed=1, ++arms)
#define intel_breadcrumbs_disarm_irq(b) (check_ticket(), (b)->irq_armed=0, ++drops)
#define atomic_inc(p) (++*(p))
#define atomic_dec(p) (--*(p))
#define atomic_read(p) (*(p))
#define list_for_each_entry_rcu(it,list,member) for ((it)=(list)->first;(it);(it)=NULL)
#define __i915_request_is_complete complete
#define test_and_clear_bit(a,b) (true)
#define spin_lock(p) ((void)0)
#define spin_unlock(p) ((void)0)
#define rcu_read_lock() ((void)0)
#define rcu_read_unlock() ((void)0)
#define list_del_rcu(p) ((void)0)
#define remove_signaling_context(b,ce) ((b)->signalers.first = NULL, true)
#define intel_timeline_is_last(t,rq) (false)
#define add_retire(b,t) abort()
#define intel_context_put(ce) ((void)0)
#define __dma_fence_signal(f) (true)
#define i915_request_put(q) do { check_ticket(); assert((q)->refs-- == 1); } while (0)
#define llist_for_each_safe(it,next_it,head) for ((it)=(head); (it) && ((next_it)=(it)->next,1); (it)=(next_it))
#define llist_entry container_of
#define list_replace(p,cb) ((cb)->first=NULL)
#define __dma_fence_signal__timestamp(f,t) assert((t)==123)
#define __dma_fence_signal__notify(f,cb) do { assert(!(cb)->first); notify(); } while (0)
#include "irq-work.h"
int main(void)
{
	struct scheduler sched = {0};
	struct engine e = {&sched};
	struct i915_request r1 = {.engine=&e,.refs=1}, r2 = {.engine=&e,.refs=1};
	struct i915_request pending = {.engine=&e,.refs=1};
	struct intel_context ce = {{&pending}};
	struct intel_breadcrumbs b = {.i915n_device=&d, .active=1, .signalers={&ce},
	    .signaled_requests=&r1.signal_node};
	r1.signal_node.next=&r2.signal_node;
	d.closed = true;
#ifdef BEFORE
	b.signalers.first=NULL;
	signal_irq_work(&b.irq_work);
	assert(unguarded && !d.enters && notices==2 && !r1.refs && !r2.refs);
	puts("Before guard. Late irq_work consumed both queued callbacks after STOP.");
#else
	signal_irq_work(&b.irq_work);
	assert(!unguarded && !d.enters && !d.exits && !notices && !reads);
	assert(r1.refs==1 && r2.refs==1 && b.signaled_requests==&r1.signal_node);
	assert(b.signalers.first==&ce);
	d.closed=false;
	close_on_detach=true;
	signal_irq_work(&b.irq_work);
	assert(!unguarded && d.enters==1 && d.exits==1 && !d.active && !reads);
	assert(notices==2 && !r1.refs && !r2.refs && !b.signaled_requests);
	assert(!arms && !drops && b.signalers.first==&ce && pending.refs==1);
	d.closed=false;
	close_on_detach=false;
	signal_irq_work(&b.irq_work);
	assert(!unguarded && reads==1 && notices==2 && arms==1 && b.irq_armed);
	pending.signaled=1;
	close_in_notify=true;
	b.active=0;
	signal_irq_work(&b.irq_work);
	assert(d.closed && notices==3 && !pending.refs && !b.signalers.first);
	assert(!drops && b.irq_armed && !unguarded && d.enters==3 && d.exits==3);
	assert(!d.active && !b.signaler_active);
	signal_irq_work(&b.irq_work);
	assert(!drops && notices==3 && d.enters==3 && d.exits==3);
	puts("Guarded irq_work. STOP before, during detach and in notification, pending HWSP, late replay passed.");
#endif
}
