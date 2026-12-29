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

/* verify returns the effective byte address decoded from the command
 * and its indirect data. Do not copy the desired result into this field. */
/* Auxiliary writes come from the trusted decoder, never from ioctl data.
 * Both service pages are present together for the private Iris dispatch.
 * Their qword stores are distinct from the shader's 32-bit target. */
struct i915n_aux_write {
	u64 address;
	u32 handle;
};
struct i915n_check3_proof {
	u64 fence, store;
	struct i915n_aux_write fine, workaround;
};
struct i915n_check3_owner {
	int (*begin)(struct drm_file *, struct i915_gem_context *, const u32 *,
		     struct n150_c3_grant *);
	bool (*valid)(struct drm_file *, const struct n150_c3_grant *);
	int (*arm)(struct drm_i915_gem_object *, struct n150_c3_binding *);
	int (*verify)(struct i915_request *, struct i915_vma *, u32, u64,
		      struct i915_vma *, const struct i915n_check3_span *,
		      u32, struct i915n_check3_proof *);
	int (*observe)(struct i915_request *, struct drm_i915_gem_object *,
		       struct n150_c3_engine *);
};
/* Bound to the first successful STOP, including during delayed retries.
 * No pointer is dereferenced from this record. */
struct i915n_stopped_engine {
	struct i915_sched_engine *scheduler;
	struct intel_engine_cs *engine;
	u32 base, class_id, resets, head;
};
#define I915N_GRANT_ORIGIN 1
struct i915n_check3 {
	/* Identities only, valid under the retained GEM context. */
	const void *grant_vm, *grant_client;
	struct drm_gem_object *source;
	struct dma_resv *reservation;
	struct sg_table *pages;
	struct drm_i915_gem_object *view;
	struct i915_gem_context *bound_ctx;
	struct drm_file *bound_file;
	const struct i915n_check3_owner *bound_owner;
	u64 iova, store, batch_bytes, fence_ctx, fence_seq;
	struct i915n_check3_span pinned[I915N_CHECK3_MAX_OBJECTS];
	struct drm_i915_gem_object *objects[I915N_CHECK3_MAX_OBJECTS];
	struct i915n_aux_write fine, workaround;
	struct sg_table *backing[I915N_CHECK3_MAX_OBJECTS];
	struct dma_resv *reservations[I915N_CHECK3_MAX_OBJECTS];
	u32 count;
	bool emitted;
	struct mutex lock;
	bool halted, aux_stopped;
	u32 halt_mask, halt_seq;
	/* Expected closed epoch and queue positions, never dereference these. */
	const struct guc_ct_buffer_desc *halt_tx, *halt_rx;
	u32 halt_epoch, halt_tail, halt_head, halt_tx_size, halt_rx_size, halt_resv;
	u64 halt_generation;
	struct i915n_stopped_engine stopped[8 * sizeof(u32)];
	u64 private_epoch;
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
