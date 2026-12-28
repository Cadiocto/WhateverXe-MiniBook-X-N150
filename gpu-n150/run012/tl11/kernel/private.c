// SPDX-License-Identifier: MIT
/* Real prepare, controller lookup, reservation and registration.
 * Fake PCI and epoch only. Do not execute any CHECK-3 operation. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>

typedef uint64_t u64;
typedef uint32_t u32;
#include <i915n_check3.h>

struct lkpi_npe_stage {
	const struct i915n_check3_owner *check3;
	const void *console, *check3_console;
	u64 check3_epoch;
	const struct i915n_check3_owner *check3_seen;
	bool visited, removing, reported, check3_validated, check3_claimed;
};
struct pci_dev {
	int vendor, device, subsystem_vendor, subsystem_device, revision;
	int bdf;
	void *bus;
	bool owned;
	struct lkpi_npe_stage *lp_stage;
};
struct drm_device { bool registered; void *primary, *render; struct pci_dev *dev; };
struct drm_i915_private {
	struct drm_device drm;
	struct { int enable_guc; } params;
	struct {
		struct i915n_check3 check3;
		int phase, private_objects, defer_lock, deferred_bo, deferred_vm;
		bool irq_ready, gem_registered, pm_enabled;
		int (*revoke_mappings)(struct drm_device *);
	} i915n;
	int gen;
	bool adl, closed;
};
#define GRAPHICS_VER(i) ((i)->gen)
#define IS_ALDERLAKE_P(i) ((i)->adl)
#define I915N_ACTIVE 3
#define i915n_memory_closed(i) ((i)->closed)
#define lkpi_pdev(p) (p)
#define to_pci_dev(p) (p)
#define pci_dev_id(p) ((p)->bdf)
#define lkpi_pci_busmaster_owned(p) ((p)->owned)
static struct drm_i915_private dev;
static struct lkpi_npe_stage held;
static struct pci_dev pci;
static int fails, calls, fault, revoked, lose_at;
static u64 source;
static int lkpi_npe_probe_epoch(struct drm_device *d, bool claimed, u64 *e)
{
	assert(d == &dev.drm && claimed == pci.owned);
	if (++calls == lose_at)
		return -EIO;
	*e = source;
	return fails;
}
static int i915n_owner_status(struct drm_i915_private *d, int e)
{ assert(d == &dev && !e); return fault; }
static int drm_illumos_gem_revoke_mappings(struct drm_device *d)
{ assert(d == &dev.drm); ++revoked; return 0; }
#define atomic_set(p,v) (*(p)=(v))
#define spin_lock_init(p) (*(p) = 1)
#define init_llist_head(p) (*(p) = 1)
#include "private.h"

#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-parameter"
static int begin(struct drm_file *f, struct i915_gem_context *ctx, const u32 *id,
		 struct n150_c3_grant *g) { abort(); }
static bool valid(struct drm_file *f, const struct n150_c3_grant *g) { abort(); }
static bool replaced(struct drm_file *f, const struct n150_c3_grant *g) { return false; }
static int arm(struct drm_i915_gem_object *o, struct n150_c3_binding *b) { abort(); }
static int verify(struct i915_request *r, struct i915_vma *v, u32 x, u64 n,
		  struct i915_vma *w, const struct i915n_check3_span *s, u32 y,
		  struct i915n_check3_proof *p) { abort(); }
static int observe(struct i915_request *r, struct drm_i915_gem_object *o,
		   struct n150_c3_engine *e) { abort(); }
#pragma GCC diagnostic pop
static const struct i915n_check3_owner expected = { begin, valid, arm, verify, observe };
static struct i915n_check3_owner ops;
static void init(void)
{
	dev = (struct drm_i915_private) { .drm.registered = true, .gen = 12,
	    .adl = true, .params.enable_guc = -1, .i915n.irq_ready = true,
	    .i915n.phase = I915N_ACTIVE, .drm.dev = &pci };
	fault = fails = calls = revoked = lose_at = 0;
	source = 23;
	ops = expected;
	held = (struct lkpi_npe_stage){ .check3 = &ops, .console = &dev,
	    .check3_console = &dev, .check3_epoch = source };
	pci = (struct pci_dev){ .vendor = 0x8086, .device = 0x46d4,
	    .subsystem_vendor = 0x1e50, .subsystem_device = 0x8039,
	    .bus = &pci, .bdf = 0x10, .lp_stage = &held };
}
int main(void)
{
	struct i915n_check3 *c = &dev.i915n.check3;

	init();
	source = 0;
	dev.gen = 9;
	dev.drm.primary = &dev;
	assert(!i915n_private_prepare(&dev) && dev.params.enable_guc == -1);
	pci.owned = true;
	assert(!i915n_private_register(&dev) && !dev.i915n.gem_registered);
	assert(!c->owner && !c->prepared && !held.check3_seen);
	for (int k = 0; k < 21; ++k) {
		init();
		switch (k) {
		case 0: dev.drm.primary = &dev; break;
		case 1: dev.drm.render = &dev; break;
		case 2: dev.drm.registered = false; break;
		case 3: dev.params.enable_guc = 3; break;
		case 4: dev.gen = 9; break;
		case 5: dev.adl = false; break;
		case 6: c->private_epoch = 33; break;
		case 7: fails = -EIO; break;
		case 8: held.check3 = NULL; break;
		case 9: held.check3_console = &pci; break;
		case 10: held.check3_epoch++; break;
		case 11: ops.begin = NULL; break;
		case 12: ops.valid = NULL; break;
		case 13: ops.arm = NULL; break;
		case 14: ops.verify = NULL; break;
		case 15: ops.observe = NULL; break;
		case 16: held.check3_claimed = true; break;
		case 17: c->prepared = true; break;
		case 18: held.visited = true; break;
		case 19: held.removing = true; break;
		case 20: held.reported = true; break;
		}
		assert(i915n_private_prepare(&dev) < 0 && dev.params.enable_guc == (k == 3 ? 3 : -1));
		assert(!dev.i915n.gem_registered && !c->owner);
	}
	for (int k = 0; k <= 38; ++k) {
		init();
		dev.i915n.private_objects = -1;
		assert(!i915n_private_prepare(&dev) && !dev.params.enable_guc);
		assert(!dev.i915n.private_objects && calls == 2);
		assert(c->private_epoch == source && held.check3_seen);
		assert(c->prepared && held.check3_seen == &ops && !c->owner && !held.check3_claimed);
		assert(dev.i915n.defer_lock && dev.i915n.deferred_bo && dev.i915n.deferred_vm);
		pci.owned = true;
		switch (k) {
		case 0: source++; break;
		case 1: source = 0; break;
		case 2: dev.drm.primary = &dev; break;
		case 3: dev.drm.render = &dev; break;
		case 4: dev.drm.registered = false; break;
		case 5: fails = -EIO; break;
		case 6: c->owner = &ops; break;
		case 7: c->i915 = &dev; break;
		case 8: dev.params.enable_guc = 1; break;
		case 9: dev.i915n.phase++; break;
		case 10: dev.i915n.irq_ready = false; break;
		case 11: dev.i915n.gem_registered = true; break;
		case 12: dev.i915n.pm_enabled = true; break;
		case 13: dev.closed = true; break;
		case 14: fault = -EIO; break;
		case 15: fails = 1; break;
		case 16: held.check3 = &expected; break;
		case 17: held.check3_epoch++; break;
		case 18: held.check3_console = &pci; break;
		case 19: held.check3_seen = NULL; break;
		case 20: ops.begin = NULL; break;
		case 21: ops.valid = replaced; break;
		case 22: ops.arm = NULL; break;
		case 23: ops.verify = NULL; break;
		case 24: ops.observe = NULL; break;
		case 25: pci.vendor++; break;
		case 26: pci.device++; break;
		case 27: pci.revision++; break;
		case 28: pci.subsystem_vendor++; break;
		case 29: pci.subsystem_device++; break;
		case 30: pci.bus = NULL; break;
		case 31: pci.bdf++; break;
		case 32: lose_at = 4; break;
		case 33: lose_at = 5; break;
		case 34: lose_at = 6; break;
		case 35: held.check3 = NULL; break;
		case 36: c->prepared = false; break;
		case 37: held.removing = true; break;
		}
		const struct i915n_check3_owner *prior = c->owner;
		struct drm_i915_private *original = c->i915;
		int ret = i915n_private_register(&dev);
		assert(!c->prepared);
		assert(!revoked);
		if (k < 38) {
			assert(ret < 0 && !dev.i915n.revoke_mappings);
			assert(c->owner == prior && c->i915 == original);
			assert(!held.check3_claimed);
			source = 23;
			fails = fault = lose_at = 0;
			assert(i915n_private_register(&dev) < 0);
			assert(c->owner == prior && c->i915 == original);
			continue;
		}
		assert(ret == 1 && dev.i915n.gem_registered && !dev.i915n.pm_enabled);
		assert(calls == 6 && held.check3_validated && held.check3_claimed && !c->prepared && c->i915 == &dev);
		assert(c->owner == &c->installed && c->owner->valid == valid);
		ops.valid = replaced;
		assert(c->owner->valid == valid);
		assert(i915n_check3_reserve(&dev, &ops) < 0 && i915n_private_register(&dev) < 0);
		assert(!dev.i915n.revoke_mappings(&dev.drm) && revoked == 1);
	}
	puts("Private role: public control, 21 prepare and 38 register refusals, one owner snapshot, no replay. No device.");
	return 0;
}
