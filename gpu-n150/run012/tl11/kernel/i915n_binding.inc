/* SPDX-License-Identifier: MIT
 * CHECK-3 only. Borrowed identities below never leave the kernel.
 * The visitor holds the private BO through the operation. The i915
 * view has its own pin. Revalidate each before using the other's data.
 */
static bool i915n_check3_origin(const struct i915n_check3 *c)
{
	return c->ctx && c->file && c->grant_vm && c->grant_client &&
	       READ_ONCE(c->ctx->vm) == c->grant_vm &&
	       READ_ONCE(c->file->driver_priv) == c->grant_client &&
	       READ_ONCE(c->ctx->file_priv) == c->grant_client &&
	       !i915_gem_context_is_closed(c->ctx);
}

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
	uint64_t dma, epoch, pa[3];
	uintptr_t kva = 0;
	size_t bytes;
	unsigned int i;

	if (!obj || !i915n_check3_origin(c) || !c->private_epoch || !c->session.live ||
	    c->session.failed || c->stopping || !c->file ||
	    c->session.last.grant.generation != c->private_epoch ||
	    i915n_memory_closed(c->i915) || !i915_gem_object_has_pinned_pages(obj))
		return false;

	/* The private DDI allocation exposes exactly three wired pages.
	 * Do not infer the physical layout from adjacent bus addresses.
	 * A merged SG entry cannot identify the second page independently. */
	st = obj->mm.pages;
	if (IS_ERR_OR_NULL(st) || !st->sgl || st->nents != 3 ||
	    st->orig_nents != 3 || st->lkpi_dma)
		return false;
	for_each_sg(st->sgl, sg, 3, i) {
		uintptr_t addr;

		if (!sg || sg_is_chain(sg) || !!sg_is_last(sg) != (i == 2) ||
		    sg->lkpi_buf || !sg_page(sg) || sg->offset ||
		    sg->length != 4096 || sg_dma_len(sg) != 4096 ||
		    sg_dma_address(sg) != 0x200000ULL + 4096 * i)
			return false;
		addr = (uintptr_t)page_address(sg_page(sg));
		if (!i)
			kva = addr;
		if (!kva || (kva & 4095) || kva > ~(uintptr_t)0 - 12287 ||
		    addr != kva + 4096 * i)
			return false;
		pa[i] = page_to_phys(sg_page(sg));
		if (!pa[i] || (pa[i] & 4095) || pa[i] >= (1ULL << 46) ||
		    (i && pa[0] == pa[i]) || (i == 2 && pa[1] == pa[2]))
			return false;
	}
	if (i != 3 ||
	    lkpi_npe_gem_current(&c->i915->drm, &gem, &resv, &dma, &bytes,
	    &epoch, kva, pa) || !gem || !resv || epoch != c->private_epoch ||
	    dma != 0x200000 || bytes != 12288 || gem->dev != &c->i915->drm ||
	    gem->size != bytes || gem->resv != resv || obj->base.resv != resv ||
	    obj->base.dev != gem->dev || obj->base.size != bytes ||
	    !i915n_check3_origin(c) || obj->mm.pages != st || !i915_gem_object_has_pinned_pages(obj) ||
	    i915n_memory_closed(c->i915))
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
