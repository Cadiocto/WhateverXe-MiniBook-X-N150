/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
typedef unsigned int uint_t;
typedef int major_t, boolean_t, domain_t, immu_devi_t, immu_t;
typedef void *iommulib_handle_t;
typedef struct dev dev_info_t;
#include "types.h"

typedef struct {
	npe_retire_t na_retire;
	immu_isolation_t *na_isolation;
	uint_t na_quarantine;
} npe_audit_t;
struct dev { npe_audit_t devi_npe_audit; };
static dev_info_t child, parent;
static immu_isolation_t box;
static npe_panel_t panel;
static npe_retire_t *r = &child.devi_npe_audit.na_retire;
static int lock, fails, phase, bad, count[3], boot;
enum { B_FALSE, B_TRUE, IMMU_RETIRE_MATCHED, IMMU_RETIRE_QI_DONE,
    IMMU_RETIRE_STILL_BLOCKED };
#define IMMU_UNITY_DID 1
#define DEVI(d) (d)
#define servicing_interrupt() 0
#define ddi_get_parent(dip) (&parent)
#define immu_activated(a) (1)
#define immu_retire_owner(d,p,g,x) ((g)==r->nr_grant && (x)==r->nr_gen)
#define immu_retire_current(...) (1)
#define immu_retire_pinned(...) (1)
#define i_ddi_npe_retire_pin_locked(...) (1)
#define immu_offer_check(...) (1)
#define immu_cold_frame(...) (1)
#define atomic_swap_uint(p,v) (*(p)=(v))
#define immu_retire_enter(...) (++lock == 1)
#define immu_retire_exit(...) assert(--lock == 0)
#define bcmp memcmp

static int
observe(const void *cookie, npe_sample_t *sample, int kind)
{
	int i = ++count[kind];
	assert(!lock);
	*sample = (npe_sample_t){ &child, boot ? (void *)&panel : (void *)r,
	    cookie, boot ? 123 : 456, 100 + i, 123, boot ? 1 : 7, 16, kind,
	    kind == NPE_ENGINE ? 15 : 112 };
	if (!boot && phase == kind) {
		npe_source_t *src = kind == 1 ? &r->nr_idle : &r->nr_drain;
		switch (bad) {
		case 1: sample->serial -= 2; break;
		case 2: sample->serial -= 1; break;
		case 3: if (i == 4) src->baseline++; break;
		case 4: if (i == 3) src->cookie = &lock; break;
		case 5: if (i == 4) src->read = NULL; break;
		case 6: if (i == 4) ++sample->gen; break;
		case 7: if (i == 4) --sample->completed; break;
		case 8: if (i == 4) return (EIO); break;
		case 9: sample->serial = 103; break;
		case 10: if (i == 4) ++sample->screen; break;
		case 11: if (i == 4) ++sample->sid; break;
		case 12: if (i == 4) ++sample->did; break;
		case 13: if (i == 4) sample->dip = &parent; break;
		case 14: if (i == 4) sample->origin = &lock; break;
		case 15: if (i == 4) sample->owner = &parent; break;
		case 16: if (i == 4) ++sample->kind; break;
		case 17: if (i == 4) sample->serial = 0; break;
		}
	}
	return (0);
}

static int engine(const void *p, npe_sample_t *s) { return observe(p,s,1); }
static int fabric(const void *p, npe_sample_t *s) { return observe(p,s,2); }
static int other(const void *p, npe_sample_t *s) { return observe(p,s,phase); }

static int
walk(int op)
{
	assert(!lock);
	if (op == 4 && bad == 21)
		(phase == 1 ? &r->nr_idle : &r->nr_drain)->cookie = &lock;
	return (op == 1 ? IMMU_RETIRE_MATCHED : op == 3 ?
	    IMMU_RETIRE_QI_DONE : IMMU_RETIRE_STILL_BLOCKED);
}
#define immu_retire_walk(d,p,r,op) walk(op)
#include "stop.h"

static void
test(int kind, int which)
{
	uint64_t receipt;
	int stop = kind == 1 ? 2 : 4;
	if (which == 21)
		stop = 4;
	if (which == 22)
		stop = 5;
	phase = kind;
	bad = which;
	memset(&child, 0, sizeof (child));
	memset(&box, 0, sizeof (box));
	memset(count, 0, sizeof (count));
	box.dip = &child;
	box.live = &panel;
	box.frozen.display.engine = (npe_source_t){ &child, engine, 100 };
	box.frozen.display.fabric = (npe_source_t){ &parent, fabric, 100 };
	box.frozen.display.screen = 123;
	panel = box.frozen;
	boot = 1;
	assert(immu_cold_witness(&box, 1));
	assert(immu_cold_witness(&box, 2));
	boot = 0;
	child.devi_npe_audit.na_isolation = &box;
	r->nr_idle = panel.display.engine;
	r->nr_drain = panel.display.fabric;
	r->nr_screen = 123;
	r->nr_gen = 456;
	r->nr_did = 7;
	r->nr_grant = r;
	for (int op = 1; op <= 5; op++) {
		if (op == stop) {
			npe_source_t *src = kind == 1 ? &r->nr_idle : &r->nr_drain;
			if (which == 18) src->read = other;
			if (which == 19) src->cookie = &lock;
			if (which == 20) src->baseline = 99;
			if (which == 22) src->read = other;
		}
		int error = i_ddi_npe_retire_v2(&child, r, 456, op, &receipt);
		assert(!lock);
		if (error) {
			assert(which && op == stop && error == EIO && !receipt &&
			    child.devi_npe_audit.na_quarantine == 1);
			assert(i_ddi_npe_retire_v2(&child, r, 456, op, &receipt) &&
			    !receipt && !lock);
			return;
		}
		assert(receipt == 456);
	}
	if (which) { fprintf(stderr," %d.%d",kind,which); fails++; }
	else assert(r->nr_idle_serial == 104 && r->nr_drain_serial == 104);
}
int
main(void)
{
	test(1, 0);
	for (int phase = 1; phase <= 2; phase++)
		for (int bad = 1; bad <= 22; bad++)
			test(phase, bad);
	fprintf(stderr,"\nSEAL to CONSUMED control OK, invalid accepted %d/44\n", fails);
#ifdef AFTER
	assert(fails == 0);
#else
	assert(fails == 20);
#endif
}
