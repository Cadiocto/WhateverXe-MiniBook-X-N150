// SPDX-License-Identifier: MIT
/* Real private preparation and registration bodies. Fake probe epoch, no PCI. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>

typedef uint64_t u64;
struct drm_device { bool registered; void *primary, *render; };
struct i915n_check3 { u64 private_epoch; void *owner, *i915; };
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
static struct drm_i915_private dev;
static int fails, calls, fault, revoked;
static u64 source;
static int lkpi_npe_probe_epoch(struct drm_device *d, bool claimed, u64 *e)
{
	assert(d == &dev.drm && claimed == !!calls++);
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
static void init(void)
{
	dev = (struct drm_i915_private) { .drm.registered = true, .gen = 12,
	    .adl = true, .params.enable_guc = -1, .i915n.irq_ready = true,
	    .i915n.phase = I915N_ACTIVE };
	fault = fails = calls = revoked = 0;
	source = 23;
}
int main(void)
{
	init();
	source = 0;
	dev.gen = 9;
	dev.drm.primary = &dev;
	assert(!i915n_private_prepare(&dev) && dev.params.enable_guc == -1);
	assert(!i915n_private_register(&dev) && !dev.i915n.gem_registered);
	for (int k = 0; k < 8; ++k) {
		init();
		switch (k) {
		case 0: dev.drm.primary = &dev; break;
		case 1: dev.drm.render = &dev; break;
		case 2: dev.drm.registered = false; break;
		case 3: dev.params.enable_guc = 3; break;
		case 4: dev.gen = 9; break;
		case 5: dev.adl = false; break;
		case 6: dev.i915n.check3.private_epoch = 33; break;
		case 7: fails = -EIO; break;
		}
		assert(i915n_private_prepare(&dev) < 0 && dev.params.enable_guc != 0);
	}
	for (int k = 0; k <= 16; ++k) {
		init();
		dev.i915n.private_objects = -1;
		assert(!i915n_private_prepare(&dev) && !dev.params.enable_guc);
		assert(!dev.i915n.private_objects);
		assert(dev.i915n.check3.private_epoch == source);
		assert(dev.i915n.defer_lock && dev.i915n.deferred_bo && dev.i915n.deferred_vm);
		dev.i915n.check3.owner = dev.i915n.check3.i915 = &dev;
		switch (k) {
		case 0: source++; break;
		case 1: source = 0; break;
		case 2: dev.drm.primary = &dev; break;
		case 3: dev.drm.render = &dev; break;
		case 4: dev.drm.registered = false; break;
		case 5: fails = -EIO; break;
		case 6: dev.i915n.check3.owner = NULL; break;
		case 7: dev.i915n.check3.i915 = NULL; break;
		case 8: dev.params.enable_guc = 1; break;
		case 9: dev.i915n.phase++; break;
		case 10: dev.i915n.irq_ready = false; break;
		case 11: dev.i915n.gem_registered = true; break;
		case 12: dev.i915n.pm_enabled = true; break;
		case 13: dev.closed = true; break;
		case 14: fault = -EIO; break;
		case 15: fails = 1; break;
		}
		int ret = i915n_private_register(&dev);
		assert(calls == 2 && !revoked);
		if (k < 16) {
			assert(ret < 0 && !dev.i915n.revoke_mappings);
			continue;
		}
		assert(ret == 1 && dev.i915n.gem_registered && !dev.i915n.pm_enabled);
		assert(!dev.i915n.revoke_mappings(&dev.drm) && revoked == 1);
	}
	puts("Private role: public control, 8 prepare and 16 register refusals, one retained revoke callback. No device.");
	return 0;
}
