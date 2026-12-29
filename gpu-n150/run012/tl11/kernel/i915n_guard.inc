/* SPDX-License-Identifier: MIT */
#include "i915n_binding.inc"
#include "i915n_iris.inc"

/* Private CHECK-3 uses flat, pinned LKPI tables. Merged entries cannot
 * identify every constituent page. This snapshot checks for changes and
 * duplicate mappings, never confers ownership of a DMA address. */
#define I915N_SG_LIMIT 1024U
struct i915n_sg_page {
	const struct scatterlist *entry;
	const void *page, *mapping;
	uintptr_t va;
	u64 pa, dma;
};

static bool i915n_check3_sg(struct i915_execbuffer *eb, bool capture)
{
	struct i915n_check3 *c = &eb->i915->i915n.check3;
	u32 i, pos = 0;

	if (!eb->i915n_pages || !c->count || c->count > I915N_CHECK3_MAX_OBJECTS)
		return false;
	for (i = 0; i < c->count; i++) {
		const struct i915n_check3_span *s = &c->pinned[i];
		struct i915_vma *v = eb->vma[i].vma;
		struct sg_table *st = c->backing[i];
		struct i915_vma_resource *r;
		u32 j, n;

		if (!v || v != s->vma || !v->obj || v->obj != c->objects[i] ||
		    v->size != s->size || !s->size || (s->size & 4095) ||
		    (s->size >> 12) > I915N_SG_LIMIT - pos ||
		    !i915_vma_is_pinned(v) || !i915_gem_object_has_pinned_pages(v->obj) ||
		    IS_ERR_OR_NULL(st) || st != v->pages || st != v->obj->mm.pages)
			return false;
		r = v->resource;
		n = s->size >> 12;
		if (!r || r != eb->i915n_res[i] || r->bi.pages != st ||
		    !st->sgl || st->nents != n || st->orig_nents != n)
			return false;
		for (j = 0; j < n; j++, pos++) {
			struct scatterlist *sg = &st->sgl[j];
			struct i915n_sg_page *saved = &eb->i915n_pages[pos];
			struct i915n_sg_page now;
			u32 k;

			if (sg_is_chain(sg) || !!sg_is_last(sg) != (j + 1 == n) ||
			    sg->lkpi_buf || !sg_page(sg) || sg->offset ||
			    sg->length != 4096 || sg_dma_len(sg) != 4096)
				return false;
			now.entry = sg;
			now.page = sg_page(sg);
			now.mapping = st->lkpi_dma;
			now.va = (uintptr_t)page_address(sg_page(sg));
			now.pa = page_to_phys(sg_page(sg));
			now.dma = sg_dma_address(sg);
			if (!now.va || !now.pa || !now.dma ||
			    ((now.va | now.pa | now.dma) & 4095) ||
			    now.pa >= (1ULL << 46) || now.dma >= (1ULL << 48))
				return false;
			if (!capture) {
				if (pos >= eb->i915n_npages || saved->entry != sg ||
				    saved->page != now.page || saved->mapping != now.mapping ||
				    saved->va != now.va || saved->pa != now.pa ||
				    saved->dma != now.dma)
					return false;
				continue;
			}
			/* Bounded, once per private submission. Subsequent
			 * comparisons are linear and need no scratch allocation. */
			for (k = 0; k < pos; k++) {
				const struct i915n_sg_page *p = &eb->i915n_pages[k];

				if (p->entry == sg || p->page == now.page || p->va == now.va ||
				    p->pa == now.pa || p->dma == now.dma)
					return false;
			}
			*saved = now;
		}
	}
	if (capture)
		eb->i915n_npages = pos;
	return pos && pos == eb->i915n_npages;
}

/* The same VM and RCS0 can serve several different logical contexts.
 * Follow the selection from eb_find_context(eb, 0) and the queue from
 * __i915_request_create. No dereference after request construction. */
static bool i915n_check3_queue(const struct i915_execbuffer *eb,
			       const struct i915_request *rq)
{
	const struct intel_context *ce = eb->i915n_ce;
	const struct intel_timeline *tl = eb->i915n_tl;
	const struct i915n_check3 *c = &eb->i915->i915n.check3;

	return ce && ce == eb->context && ce == rq->context &&
	       rcu_access_pointer(ce->gem_context) == c->ctx &&
	       tl && tl == ce->timeline && tl == i915_request_timeline(rq) &&
	       tl->fence_context == rq->fence.context &&
	       (!c->rq || (c->rq == rq && c->timeline == tl)) &&
	       !eb->composite_fence && rq->batch_res &&
	       rq->batch_res == eb->i915n_res[0];
}

/* Under the execbuffer locks, between request construction and BB_START.
 * A VMA is only borrowed until eb drops the pins. Never dereference a
 * saved VMA after emission, including during delayed retirement. */
static bool i915n_check3_match(struct i915_execbuffer *eb, struct i915_request *rq)
{
	struct i915n_check3 *c = &eb->i915->i915n.check3;
	struct i915_gpu_error *error = &eb->i915->gpu_error;
	unsigned int i, j, targets = 0, service = 0;

	/* valid() can poll the console and run completion callbacks. Do
	 * not call it after sampling the request, pages or VMA state. */
	if (!c->owner || c->owner != c->bound_owner || !c->file ||
	    c->file != c->bound_file || !c->owner->valid(c->file, &c->session.last.grant))
		return false;
	if (!rq || !rq->context || !rq->engine || !c->ctx || !eb->args ||
	    !i915n_check3_queue(eb, rq) ||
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
	if (!!c->fine.handle != !!c->workaround.handle ||
	    (c->fine.handle && c->fine.handle == c->workaround.handle) ||
	    (!c->fine.handle && (c->fine.address || c->workaround.address)))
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
		/* Match the snapshot once after verification and again immediately
		 * before emission. An object or VMA reference alone is insufficient. */
		r = v->resource;
		if (v->obj->base.dev != &eb->i915->drm ||
		    !c->reservations[i] || v->obj->base.resv != c->reservations[i] ||
		    IS_ERR_OR_NULL(c->backing[i]) || v->pages != c->backing[i] ||
		    v->obj->mm.pages != v->pages || !i915_gem_object_has_pinned_pages(v->obj) ||
		    !r || r != eb->i915n_res[i] || r->vm != v->vm ||
		    r->bi.pages != v->pages ||
		    r->start != s->start || r->vma_size != s->size ||
		    (s->write && r->bi.readonly))
			return false;
		for (j = 0; j < i; ++j)
			if (c->backing[j] == c->backing[i] ||
			    c->reservations[j] == c->reservations[i])
				return false;
		if (v->obj != c->obj) {
			const struct i915n_aux_write *a;

			if (!s->write)
				continue;
			if (s->handle == c->fine.handle)
				a = &c->fine;
			else if (s->handle == c->workaround.handle)
				a = &c->workaround;
			else
				return false;
			if (s->size != 4096 || (a->address & 7) ||
			    a->address < s->start || a->address - s->start > 4088)
				return false;
			service++;
			continue;
		}
		if (r->bi.readonly || r->bi.pages != c->pages ||
		    v->pages != c->pages || r->vm != v->vm ||
		    r->start != s->start || r->vma_size != 12288 ||
		    !s->write || s->handle != c->session.last.handle ||
		    c->store != s->start + 1535 * sizeof(u32))
			return false;
		targets++;
	}
	if (targets != 1 || service != (c->fine.handle ? 2U : 0U))
		return false;
	/* Reject an incomplete Iris report even when both service flags
	 * were missing. The owner still verifies non-Iris requests. */
	if ((service || c->batch_bytes == sizeof(c3_ref_batch)) &&
	    (!service || !i915n_iris_reference(c)))
		return false;
	return i915n_check3_origin(c) && i915n_check3_sg(eb, false) &&
	       i915n_check3_queue(eb, rq) &&
	       !READ_ONCE(rq->fence.error) &&
	       !READ_ONCE(rq->engine->gt->reset.flags) &&
	       c->reset == i915_reset_count(error) &&
	       c->engine_reset == i915_reset_engine_count(error, rq->engine) &&
	       !i915n_memory_closed(eb->i915);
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
