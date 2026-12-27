/* SPDX-License-Identifier: MIT
 * CHECK-3 only. Borrowed identities below never leave the kernel.
 * The visitor holds the private BO through the operation. The i915
 * view has its own pin. Revalidate each before using the other's data.
 */
static bool i915n_check3_backing(struct i915n_check3 *c, bool bind)
{
#ifdef I915N_DISPLAY
	return false;
#else
	struct drm_gem_object *gem;
	struct dma_resv *resv;
	struct drm_i915_gem_object *obj = c->obj;
	struct scatterlist *sg;
	struct sg_table *st;
	uint64_t dma, epoch;
	size_t bytes, done = 0;
	unsigned int i;

	if (!obj || !c->ctx || !c->private_epoch || !c->session.live ||
	    c->session.failed || c->stopping || !c->file ||
	    c->session.last.grant.generation != c->private_epoch ||
	    i915n_memory_closed(c->i915) ||
	    lkpi_npe_gem_current(&c->i915->drm, &gem, &resv, &dma, &bytes, &epoch) ||
	    !gem || !resv || epoch != c->private_epoch || dma != 0x200000 ||
	    bytes != 12288 || gem->dev != &c->i915->drm || gem->size != bytes ||
	    gem->resv != resv || obj->base.resv != resv ||
	    obj->base.dev != gem->dev || obj->base.size != bytes ||
	    !i915_gem_object_has_pinned_pages(obj))
		return false;
	st = obj->mm.pages;
	if (IS_ERR_OR_NULL(st) || !st->sgl || !st->nents || st->nents > 3)
		return false;
	for_each_sg(st->sgl, sg, st->nents, i) {
		size_t len;

		if (!sg)
			return false;
		len = sg_dma_len(sg);
		if (sg_dma_address(sg) != dma + done || !len || (len & 4095) ||
		    len > bytes - done)
			return false;
		done += len;
	}
	if (done != bytes || i != st->nents)
		return false;
	if (bind) {
		if (c->source || c->pages || c->reservation)
			return false;
		c->source = gem;
		c->reservation = resv;
		c->pages = st;
		c->iova = dma;
		c->view = obj;
		c->bound_ctx = c->ctx;
		c->bound_file = c->file;
		c->bound_owner = c->owner;
	}
	return c->source == gem && c->reservation == resv && c->pages == st &&
	       c->iova == dma && c->view == obj && c->bound_ctx == c->ctx &&
	       c->bound_file == c->file && c->bound_owner == c->owner;
#endif
}
