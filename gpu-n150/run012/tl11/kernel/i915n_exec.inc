/* SPDX-License-Identifier: MIT
 * Run before emission. eb retains the context, VMAs and request. Never
 * accept a GL name, scalar seqno or userspace-provided address as proof.
 * The owner must validate the pinned code, access range and descriptors
 * without sleeping on the execbuffer locks.
 */
#include "i915n_guard.inc"

static int i915n_check3_capture(struct i915_execbuffer *eb)
{
	struct i915n_check3 *c = &eb->i915->i915n.check3;
	struct i915_request *rq = eb->requests[0];
	struct i915_gpu_error *error = &eb->i915->gpu_error;
	struct i915_vma *target = NULL;
	struct intel_engine_cs *engine;
	struct i915n_check3_span spans[I915N_CHECK3_MAX_OBJECTS];
	struct i915n_check3_proof proof = {0};
	unsigned int i, j;
	int err = -EPERM;

	if (!c->owner)
		return c->private_epoch ? -EPERM : 0;
	if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping || !c->session.live || c->session.failed || c->file != eb->file ||
	    c->session.last.op != N150_C3_BIND || c->ctx != eb->gem_context ||
	    !c->obj || c->rq || !rq || eb->num_batches != 1 ||
	    !eb->batches[0] || !eb->batches[0]->vma || eb->composite_fence ||
	    !c->owner->valid(c->file, &c->session.last.grant))
		goto out;
	/* Keep the selected context and queue across the owner callbacks.
	 * The construction lock covers these pointers up to emission. */
	eb->i915n_ce = eb->context;
	eb->i915n_tl = i915_request_timeline(rq);
	engine = rq->engine;
	if (!engine || !engine->gt || engine->gt != eb->i915->gt[0] ||
	    engine != engine->gt->engine[RCS0] || engine->id != RCS0 ||
	    engine->class != RENDER_CLASS || engine->instance ||
	    !rq->context || READ_ONCE(engine->gt->reset.flags) ||
	    rq->i915 != eb->i915 || !rq->fence.context || !rq->fence.seqno)
		goto out;
	if (!rq->context->vm || !eb->exec || !eb->args ||
	    eb->args->buffer_count < 2 ||
	    eb->args->buffer_count > I915N_CHECK3_MAX_OBJECTS ||
	    eb->batch_start_offset || !eb->batch_len[0] ||
	    eb->batch_len[0] != eb->args->batch_len)
		goto out;
	for (i = 0; i < eb->args->buffer_count; i++) {
		struct eb_vma *ev = &eb->vma[i];

		struct i915_vma *v = ev->vma;
		const struct drm_i915_gem_exec_object2 *o = ev->exec;
		struct i915n_check3_span *s = &spans[i];

		if (!v || !v->obj || !o || o != &eb->exec[i] || !o->handle ||
		    v->vm != rq->context->vm || !i915_vma_is_pinned(v) ||
		    !i915_vma_is_bound(v, I915_VMA_LOCAL_BIND) ||
		    !(o->flags & EXEC_OBJECT_PINNED) ||
		    ((o->flags ^ ev->flags) & EXEC_OBJECT_WRITE))
			goto out;
		eb->i915n_res[i] = v->resource;
		c->objects[i] = v->obj;
		c->backing[i] = v->pages;
		c->reservations[i] = v->obj->base.resv;
		s->vma = v;
		s->handle = o->handle;
		s->write = !!(ev->flags & EXEC_OBJECT_WRITE);
		s->start = i915_vma_offset(v);
		s->size = v->size;
		if (s->start != o->offset || !s->size ||
		    s->size != v->obj->base.size ||
		    ((s->start | s->size) & 4095) ||
		    s->start >= (1ULL << 48) || s->size > (1ULL << 48) - s->start ||
		    (!i && (s->write || eb->batch_len[0] > s->size)))
			goto out;
		for (j = 0; j < i; ++j) {
			const struct i915n_check3_span *p = &spans[j];

			if (p->handle == s->handle || p->vma->obj == v->obj ||
			    (s->start < p->start + p->size &&
			    p->start < s->start + s->size))
				goto out;
		}
		if (v->obj != c->obj)
			continue;
		if (target || !ev->exec || ev->exec->handle != c->session.last.handle ||
		    !(ev->flags & EXEC_OBJECT_WRITE) || is_batch_buffer(eb, i) ||
		    ev->vma->vm != rq->context->vm || ev->vma->size != 12288 ||
		    !i915_vma_is_bound(ev->vma, I915_VMA_LOCAL_BIND))
			goto out;
		target = ev->vma;
	}
	if (!target)
		goto out;
	c->reset = i915_reset_count(error);
	c->engine_reset = i915_reset_engine_count(error, engine);
	c->count = eb->args->buffer_count;
	c->batch_bytes = eb->batch_len[0];
	c->fence_ctx = rq->fence.context;
	c->fence_seq = rq->fence.seqno;
	memcpy(c->pinned, spans, sizeof(*spans) * c->count);
	if (!i915n_check3_origin(c) || !i915n_check3_sg(eb, true)) {
		err = -EIO;
		goto out;
	}
	err = c->owner->verify(rq, eb->batches[0]->vma, eb->batch_start_offset,
			       eb->batch_len[0], target, spans,
			       c->count, &proof);
	c->fence_id = proof.fence;
	c->store = proof.store;
	c->fine = proof.fine;
	c->workaround = proof.workaround;
	if (err || !c->fence_id || !i915n_check3_match(eb, rq) ||
	    !i915_request_timeline(rq)) {
		err = err < 0 ? err : -EIO;
		goto out;
	}
	c->rq = i915_request_get(rq);
out:
	if (err && c->file == eb->file && c->session.live) {
		c->session.failed = 1;
		if (!c->session.primary)
			c->session.primary = err;
	}
	mutex_unlock(&c->lock);
	return err;
}
