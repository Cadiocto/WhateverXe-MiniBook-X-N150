/* SPDX-License-Identifier: MIT */
#include "i915n_binding.inc"

/* Under the execbuffer locks, between request construction and BB_START.
 * A VMA is only borrowed until eb drops the pins. Never dereference a
 * saved VMA after emission, including during delayed retirement. */
static bool i915n_check3_match(struct i915_execbuffer *eb, struct i915_request *rq)
{
	struct i915n_check3 *c = &eb->i915->i915n.check3;
	struct i915_gpu_error *error = &eb->i915->gpu_error;
	unsigned int i, targets = 0;

	/* valid() can poll the console and run completion callbacks. Do
	 * not call it after sampling the request, pages or VMA state. */
	if (!c->owner || c->owner != c->bound_owner || !c->file ||
	    c->file != c->bound_file || !c->owner->valid(c->file, &c->session.last.grant))
		return false;
	if (!rq || !rq->context || !rq->engine || !c->ctx || !eb->args ||
	    !eb->i915->gt[0] || rq->engine->gt != eb->i915->gt[0] ||
	    rq->i915 != eb->i915 || rq->engine->id != RCS0 ||
	    rq->engine->class != RENDER_CLASS || rq->engine->instance ||
	    i915_gem_context_is_closed(c->ctx) ||
	    !eb->exec || !eb->vma || c->emitted || c->i915 != eb->i915 ||
	    c->ctx != eb->gem_context || c->file != eb->file ||
	    c->session.last.op != N150_C3_BIND || eb->requests[0] != rq ||
	    !rq->context->vm || rq->context->vm != c->ctx->vm ||
	    rq->context->engine != rq->engine || rq->engine != eb->i915->gt[0]->engine[RCS0] ||
	    !c->count || c->count > I915N_CHECK3_MAX_OBJECTS ||
	    eb->args->buffer_count != c->count || eb->batches[0] != &eb->vma[0] ||
	    eb->num_batches != 1 || eb->trampoline || eb->batch_start_offset ||
	    eb->batch_len[0] != c->batch_bytes || eb->args->batch_len != c->batch_bytes ||
	    c->signal_handle != eb->i915n_signal_handle || !c->fence_id ||
	    c->fence_ctx != rq->fence.context || c->fence_seq != rq->fence.seqno ||
	    READ_ONCE(rq->fence.error) || READ_ONCE(rq->engine->gt->reset.flags) ||
	    c->reset != i915_reset_count(error) ||
	    c->engine_reset != i915_reset_engine_count(error, rq->engine) ||
	    !i915n_check3_backing(c, false))
		return false;
	for (i = 0; i < c->count; i++) {
		const struct i915n_check3_span *s = &c->pinned[i];
		const struct eb_vma *ev = &eb->vma[i];
		struct i915_vma *v = ev->vma;
		struct i915_vma_resource *r;

		if (!v || v != s->vma || !v->obj || v->obj != c->objects[i] ||
		    v->vm != rq->context->vm || !i915_vma_is_pinned(v) ||
		    !i915_vma_is_bound(v, I915_VMA_LOCAL_BIND) ||
		    ev->exec != &eb->exec[i] || ev->exec->handle != s->handle ||
		    ev->exec->offset != s->start || i915_vma_offset(v) != s->start ||
		    v->size != s->size || v->obj->base.size != s->size ||
		    !(ev->exec->flags & EXEC_OBJECT_PINNED) ||
		    !!(ev->flags & EXEC_OBJECT_WRITE) != s->write ||
		    !!(ev->exec->flags & EXEC_OBJECT_WRITE) != s->write)
			return false;
		if (v->obj != c->obj)
			continue;
		r = v->resource;
		if (!r || r->bi.readonly || r->bi.pages != c->pages ||
		    v->pages != c->pages || r->vm != v->vm ||
		    r->start != s->start || r->vma_size != 12288 ||
		    !s->write || s->handle != c->session.last.handle ||
		    c->store != s->start + 1535 * sizeof(u32))
			return false;
		targets++;
	}
	return targets == 1 && !i915n_memory_closed(eb->i915);
}

static int i915n_check3_preemit(struct i915_execbuffer *eb, struct i915_request *rq,
			       struct i915_vma *batch, u64 len)
{
	struct i915n_check3 *c = &eb->i915->i915n.check3;
	int err = -EIO;

	/* Only an ordinary device can omit the private owner. */
	if (!c->owner && !c->private_epoch)
		return 0;
	if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->rq == rq && batch == c->pinned[0].vma && len == c->batch_bytes &&
	    i915n_check3_match(eb, rq)) {
		c->emitted = true;
		err = 0;
	} else {
		c->session.failed = 1;
		if (!c->session.primary)
			c->session.primary = err;
	}
	mutex_unlock(&c->lock);
	return err;
}
