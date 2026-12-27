/* SPDX-License-Identifier: MIT
 * Run before emission. eb retains the context, VMAs and request. Never
 * accept a GL name, scalar seqno or userspace-provided address as proof.
 * The owner must validate the pinned code, access range and descriptors
 * without sleeping on the execbuffer locks.
 */
static int i915n_check3_capture(struct i915_execbuffer *eb)
{
	struct i915n_check3 *c = &eb->i915->i915n.check3;
	struct i915_request *rq = eb->requests[0];
	struct i915_gpu_error *error = &eb->i915->gpu_error;
	struct i915_vma *target = NULL;
	struct intel_engine_cs *engine;
	unsigned int i;
	int err = -EPERM;

	if (!c->owner)
		return 0;
	if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping || !c->session.live || c->session.failed || c->file != eb->file ||
	    c->session.last.op != N150_C3_BIND || c->ctx != eb->gem_context ||
	    !c->obj || c->rq || !rq || eb->num_batches != 1 ||
	    !eb->batches[0] || !eb->batches[0]->vma || eb->composite_fence ||
	    !c->owner->valid(c->file, &c->session.last.grant))
		goto out;
	engine = rq->engine;
	if (!engine || !engine->gt || engine->gt != eb->i915->gt[0] ||
	    engine != engine->gt->engine[RCS0] || engine->id != RCS0 ||
	    engine->class != RENDER_CLASS || engine->instance ||
	    !rq->context || READ_ONCE(engine->gt->reset.flags) ||
	    rq->i915 != eb->i915 || !rq->fence.context || !rq->fence.seqno)
		goto out;
	for (i = 0; i < eb->args->buffer_count; i++) {
		struct eb_vma *ev = &eb->vma[i];

		if (!ev->vma || ev->vma->obj != c->obj)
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
	err = c->owner->verify(rq, eb->batches[0]->vma, eb->batch_start_offset,
			       eb->batch_len[0], target, &c->fence_id);
	if (err || !c->fence_id || i915n_memory_closed(eb->i915) ||
	    !c->owner->valid(c->file, &c->session.last.grant)) {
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
