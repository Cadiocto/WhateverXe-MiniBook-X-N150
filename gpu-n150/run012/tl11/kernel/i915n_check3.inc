/* SPDX-License-Identifier: MIT
 * Compiled in i915_driver.c only in the paired Gate profile. */
#include "gem/i915_gem_context.h"
#include "gem/i915_gem_object.h"
#include <drm/drm_syncobj.h>

/* Bind once, under the exclusive PCI reservation, before drm_dev_register. */
int i915n_check3_reserve(struct drm_i915_private *i915,
			const struct i915n_check3_owner *o)
{
	struct pci_dev *d = to_pci_dev(i915->drm.dev);
	struct i915n_check3 *c = &i915->i915n.check3;

	if (!o || !o->begin || !o->valid || !o->arm || !o->verify ||
	    !o->observe || !o->stop || d->vendor != 0x8086 ||
	    d->device != 0x46d4 || d->subsystem_vendor != 0x1e50 ||
	    d->subsystem_device != 0x8039 || d->revision || !d->bus ||
	    pci_dev_id(d) != 0x10 || i915->i915n.phase != I915N_ACTIVE ||
	    i915->i915n.gem_registered || !lkpi_pci_busmaster_owned(d) ||
	    i915n_memory_closed(i915) || c->owner)
		return -EPERM;
	c->i915 = i915;
	c->owner = o;
	return 0;
}

static bool check3_current(struct i915n_check3 *c)
{
	return c->file && c->ctx && c->i915->i915n.phase == I915N_LIVE &&
	       !i915n_memory_closed(c->i915) &&
	       !i915_gem_context_is_closed(c->ctx) &&
	       c->owner->valid(c->file, &c->session.last.grant);
}

static int check3_begin(void *arg, const u32 *id, u32 ctx_id,
			struct n150_c3_grant *g)
{
	struct i915n_check3 *c = arg;
	struct i915_gem_context *ctx;
	int err;

	ctx = i915_gem_context_lookup(c->file->driver_priv, ctx_id);
	if (IS_ERR(ctx))
		return PTR_ERR(ctx);
	if (!i915_gem_context_has_full_ppgtt(ctx) ||
	    i915_gem_context_is_closed(ctx)) {
		i915_gem_context_put(ctx);
		return -EPERM;
	}
	err = c->owner->begin(c->file, ctx, id, g);
	if (err) {
		i915_gem_context_put(ctx);
		return err;
	}
	c->ctx = ctx;
	return 0;
}

static int check3_bind(void *arg, u32 handle, struct n150_c3_binding *b)
{
	struct i915n_check3 *c = arg;
	struct drm_i915_gem_object *obj;
	int err;

	if (!check3_current(c))
		return -EIO;
	obj = i915_gem_object_lookup(c->file, handle);
	if (!obj)
		return -ENOENT;
	if (obj->base.dev != &c->i915->drm || obj->base.size != 12288 ||
	    !i915_gem_object_is_shmem(obj) || i915_gem_object_is_userptr(obj)) {
		i915_gem_object_put(obj);
		return -EINVAL;
	}
	err = i915_gem_object_pin_pages_unlocked(obj);
	if (err) {
		i915_gem_object_put(obj);
		return err;
	}
	c->obj = obj; /* pinned even on a partial arm, until a verified STOP */
	return check3_current(c) ? c->owner->arm(obj, b) : -EIO;
}

static int check3_job(void *arg, u32 handle, struct n150_c3_job *j)
{
	struct i915n_check3 *c = arg;
	struct drm_syncobj *s;
	struct dma_fence *f;
	bool same;

	if (!c->rq || !check3_current(c))
		return -EIO;
	s = drm_syncobj_find(c->file, handle);
	if (!s)
		return -ENOENT;
	f = drm_syncobj_fence_get(s);
	same = f == &c->rq->fence;
	dma_fence_put(f);
	drm_syncobj_put(s);
	if (!same)
		return -EINVAL;
	j->timeline = c->rq->fence.context;
	j->seqno = c->rq->fence.seqno;
	j->fence = c->fence_id;
	return 0;
}

static int check3_retired(void *arg, struct n150_c3_job *j,
			  struct n150_c3_engine *e)
{
	struct i915n_check3 *c = arg;
	struct i915_request *rq = c->rq;
	struct i915_gpu_error *error = &c->i915->gpu_error;
	int err;

	if (!rq || !check3_current(c) ||
	    c->reset != i915_reset_count(error) ||
	    c->engine_reset != i915_reset_engine_count(error, rq->engine) ||
	    READ_ONCE(rq->engine->gt->reset.flags) || READ_ONCE(rq->fence.error))
		return -EIO;
	/* GLsync may signal before the retirement callback has unpinned. */
	if (!atomic_read_acquire(&rq->i915n_hw_retired))
		return -EAGAIN;
	if (dma_fence_get_status(&rq->fence) != 1)
		return -EIO;
	err = c->owner->observe(rq, c->obj, e);
	if (err)
		return err;
	if (c->reset != i915_reset_count(error) ||
	    c->engine_reset != i915_reset_engine_count(error, rq->engine) ||
	    READ_ONCE(rq->engine->gt->reset.flags) ||
	    !check3_current(c) || READ_ONCE(rq->fence.error))
		return -EIO;
	j->timeline = rq->fence.context;
	j->seqno = rq->fence.seqno;
	j->fence = c->fence_id;
	return 0;
}

static int check3_stop(void *arg, struct n150_c3_stop *stop)
{
	struct i915n_check3 *c = arg;

	struct drm_i915_private *i915 = c->i915;
	struct i915n_lifetime *life = &i915->i915n;
	struct pci_dev *d = to_pci_dev(i915->drm.dev);
	int err = -EBUSY;

	/* Terminal software cutoff. In-flight IO tickets must leave before
	 * starting the provider transition. No lock across CPU/GPU drains. */
	c->stopping = true;
	atomic_fetch_or(I915N_SUBMIT_STOP, &life->submission_gate);
	WRITE_ONCE(life->closed, true);
	i915->do_release = false;
	mutex_unlock(&c->lock);
	if (atomic_read_acquire(&life->submission_gate) != I915N_SUBMIT_STOP)
		goto out;
	if (!c->cpu_revoked) {
		err = life->gem_registered && life->revoke_mappings ?
			life->revoke_mappings(&i915->drm) : -EOPNOTSUPP;
		if (err)
			goto out;
		c->cpu_revoked = true;
	}
	/* Only the serialized PCI owner can revoke and release master. */
	err = c->owner->stop(i915, stop);
	if (!err && (!lkpi_pci_io_closed(d) || !lkpi_pci_unbind_ok(d) ||
		     lkpi_pci_busmaster_quarantined(d) || lkpi_pci_busmaster_owned(d) ||
		     i915n_release_blocked(i915))) {
		/* The owner already consumed STOP. Invalidate its receipt,
		 * not the completed transition. n150_check3_close seals the
		 * session and reports -EIO without ever replaying stop().
		 * No valid receipt is installed for check3_collect(). */
		*stop = (struct n150_c3_stop){0};
	}
out:
	mutex_lock(&c->lock);
	c->stopping = false;
	return err;
}

static const struct n150_check3_ops check3_ops = {
	.begin = check3_begin, .bind = check3_bind, .job = check3_job,
	.retired = check3_retired, .stop = check3_stop,
};

/* No release on a malformed or partial receipt. Retry is possible on EBUSY. */
static int check3_collect(struct i915n_check3 *c)
{
	if (!c->ctx)
		return 0;
	if (c->session.live || c->session.last.stop.flags != N150_C3_STOP_OK ||
	    !c->cpu_revoked || !lkpi_pci_io_closed(to_pci_dev(c->i915->drm.dev)) ||
	    i915n_release_blocked(c->i915))
		return -EIO;
	if (c->rq)
		i915_request_put(c->rq);
	if (c->obj) {
		i915_gem_object_unpin_pages(c->obj);
		i915_gem_object_put(c->obj);
	}
	i915_gem_context_put(c->ctx);
	c->rq = NULL;
	c->obj = NULL;
	c->ctx = NULL;
	return 0;
}

static int n150_check3_ioctl(struct drm_device *dev, void *data, struct drm_file *file)
{
	struct i915n_check3 *c = &to_i915(dev)->i915n.check3;
	struct n150_check3_frame *m = data;
	int err;

	if (drm_illumos_ioctl_user_cmd() != (u32)DRM_IOCTL_I915_N150_CHECK3 ||
	    !drm_is_render_client(file) || !file->driver_priv)
		return -EINVAL;
	if (!c->owner)
		return -EOPNOTSUPP;
	if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping) {
		mutex_unlock(&c->lock);
		return -EBUSY;
	}
	err = -EPERM;
	if (m->op == N150_C3_BEGIN && !c->session.spent &&
	    !i915n_memory_closed(c->i915) && c->i915->i915n.phase == I915N_LIVE)
		c->file = file;
	if (c->file == file) {
		err = n150_check3_dispatch(&c->session, m, &check3_ops, c);
		if (!c->session.live) {
			int release = check3_collect(c);

			if (!err)
				err = release;
			c->file = NULL;
		}
	}
	mutex_unlock(&c->lock);
	return err;
}

/* Called by the owner's process-context watchdog independently of close. */
static int check3_close_file(struct drm_i915_private *i915, struct drm_file *file)
{
	struct i915n_check3 *c = &i915->i915n.check3;
	int err = 0;

	if (!c->owner)
		return 0;
	if (file)
		mutex_lock(&c->lock);
	else if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping) {
		if (file && file == c->file)
			c->file = NULL;
		err = -EBUSY;
	} else if (!file || file == c->file) {
		err = n150_check3_close(&c->session, &check3_ops, c);
		c->file = NULL;
		if (!err)
			err = check3_collect(c);
	}
	mutex_unlock(&c->lock);
	return err;
}

/*
 * The independent owner may time out while the DRM thread holds c->lock
 * or before BEGIN returns. Close admission before trying that lock. An
 * absent session is not a successful STOP: there is then no generation
 * against which a hardware receipt could be checked.
 */
int i915n_check3_cancel(struct drm_i915_private *i915)
{
	struct i915n_lifetime *life = &i915->i915n;
	struct i915n_check3 *c = &life->check3;
	int err;

	if (!READ_ONCE(c->owner))
		return -ENODEV;

	atomic_fetch_or(I915N_SUBMIT_STOP, &life->submission_gate);
	WRITE_ONCE(life->closed, true);
	WRITE_ONCE(i915->do_release, false);
	err = check3_close_file(i915, NULL);
	if (err)
		return err;

	/* Verify under the session mutex, even when close or an earlier
	 * watchdog won the race. Never count lack of work as a drain. */
	if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping || c->session.live ||
	    atomic_read_acquire(&life->submission_gate) != I915N_SUBMIT_STOP) {
		err = -EBUSY;
	} else if (!c->cpu_revoked || c->ctx || c->obj || c->rq || c->timeline ||
		   !c->session.last.grant.generation ||
		   c->session.last.stop.flags != N150_C3_STOP_OK ||
		   c->session.last.stop.reserved ||
		   c->session.last.stop.idle_generation != c->session.last.grant.generation ||
		   c->session.last.stop.drain_generation != c->session.last.grant.generation ||
		   i915n_release_blocked(i915)) {
		err = -EIO;
	}
	mutex_unlock(&c->lock);
	return err;
}
