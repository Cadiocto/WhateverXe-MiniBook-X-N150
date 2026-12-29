/* SPDX-License-Identifier: MIT
 * Probe the actual intel_root_gt_init_early body. Only the allocator,
 * the minimum data layout and the caller of common init are fixtures. */
#include <assert.h>
#include <errno.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct intel_gt;
struct drm_i915_private {
	int drm;
	int uncore;
	struct intel_gt *gt[2];
};
struct intel_gt {
	struct drm_i915_private *i915;
	int *uncore;
	int *irq_lock;
};

#define GFP_KERNEL 1
static struct drm_i915_private dev;
static struct intel_gt root, sentinel;
static int lock_storage;
static int fail_at, allocations, common_calls, visible_during_lock_alloc;

static void *drmm_kzalloc(int *drm, size_t size, int flags)
{
	assert(drm == &dev.drm && flags == GFP_KERNEL);
	switch (++allocations) {
	case 1:
		assert(size == sizeof(root) && dev.gt[0] == NULL);
		return fail_at == 1 ? NULL : &root;
	case 2:
		assert(size == sizeof(lock_storage));
		assert(root.i915 == &dev && root.uncore == &dev.uncore);
		assert(dev.gt[0] == NULL || dev.gt[0] == &root);
		visible_during_lock_alloc = dev.gt[0] != NULL;
		return fail_at == 2 ? NULL : &lock_storage;
	default:
		abort();
	}
}

static void intel_gt_common_init_early(struct intel_gt *gt)
{
	assert(gt == &root && gt == dev.gt[0]);
	assert(gt->i915 == &dev && gt->uncore == &dev.uncore);
	assert(gt->irq_lock == &lock_storage);
	assert(++common_calls == 1);
}

#include "body.inc"

int main(int argc, char **argv)
{
	assert(argc == 2 && (!strcmp(argv[1], "prior") || !strcmp(argv[1], "fixed")));
	const int prior = !strcmp(argv[1], "prior");
	for (fail_at = 0; fail_at < 3; fail_at++) {
		dev = (struct drm_i915_private){.gt = { NULL, &sentinel }};
		root = (struct intel_gt){0};
		allocations = common_calls = visible_during_lock_alloc = 0;
		const int ret = intel_root_gt_init_early(&dev);
		assert(ret == (fail_at ? -ENOMEM : 0));
		assert(allocations == (fail_at == 1 ? 1 : 2));
		assert(visible_during_lock_alloc == (prior && fail_at != 1));
		assert(dev.gt[1] == &sentinel);
		assert(common_calls == !fail_at);
		if (fail_at == 2 && prior)
			assert(dev.gt[0] == &root && !dev.gt[0]->irq_lock);
		else
			assert(dev.gt[0] == (fail_at ? NULL : &root));
		printf("%s allocation_failure=%d rc=%d visible_during_second=%d root_at_exit=%d common=%d\n",
		       argv[1], fail_at, ret, visible_during_lock_alloc, !!dev.gt[0], common_calls);
	}
	return 0;
}
