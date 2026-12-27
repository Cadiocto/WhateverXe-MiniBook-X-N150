/* SPDX-License-Identifier: MIT */
#ifndef I915N_CHECK3_H
#define I915N_CHECK3_H
#include "check3_session.h"
#include <linux/mutex.h>
struct drm_file;
struct drm_i915_private;
struct drm_i915_gem_object;
struct i915_gem_context;
struct i915_request;
struct i915_vma;

/*
 * Kernel-only contract. The console keeps the reservation and watchdog
 * independently of the DRM fd. The table must outlive the driver. No user
 * can install an owner or submit a receipt. Verify the pinned batch and
 * its indirect buffers. Completion alone never proves a shader or write.
 */
/* Only valid during verification, under the execbuffer locks.
 * GPU addresses have already passed gen8_noncanonical_addr().
 */
#define I915N_CHECK3_MAX_OBJECTS 16
struct i915n_check3_span {
	struct i915_vma *vma;
	u64 start, size;
	u32 handle, write;
};

struct i915n_check3_owner {
	int (*begin)(struct drm_file *, struct i915_gem_context *, const u32 *,
		     struct n150_c3_grant *);
	bool (*valid)(struct drm_file *, const struct n150_c3_grant *);
	int (*arm)(struct drm_i915_gem_object *, struct n150_c3_binding *);
	int (*verify)(struct i915_request *, struct i915_vma *, u32, u64,
		      struct i915_vma *, const struct i915n_check3_span *,
		      u32, u64 *);
	int (*observe)(struct i915_request *, struct drm_i915_gem_object *,
		       struct n150_c3_engine *);
	int (*stop)(struct drm_i915_private *, struct n150_c3_stop *);
};
struct i915n_check3 {
	struct mutex lock;
	bool halted, aux_stopped;
	struct n150_check3_session session;
	const struct i915n_check3_owner *owner;
	struct drm_i915_private *i915;
	struct drm_file *file;
	struct i915_gem_context *ctx;
	struct drm_i915_gem_object *obj;
	struct i915_request *rq;
	u64 fence_id;
	u32 reset, engine_reset;
	bool stopping, cpu_revoked;
};
int i915n_check3_reserve(struct drm_i915_private *, const struct i915n_check3_owner *);
int i915n_check3_cancel(struct drm_i915_private *);
#endif
