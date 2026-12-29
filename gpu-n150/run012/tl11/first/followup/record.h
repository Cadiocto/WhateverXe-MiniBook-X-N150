/* SPDX-License-Identifier: MIT
 * Linux test only. Replay a bounded userspace no-op shim record against the
 * actual admission code. No pointer in the serialized frame is trusted.
 * Optional per-object sizes are supplied by the shim at submit time.
 * The request and VMA bindings below are fixtures. No hardware commands. */
static unsigned range_checks;
static int inspect_ranges(struct i915_request *rq, struct i915_vma *batch,
    u32 start, u64 bytes, struct i915_vma *target,
    const struct i915n_check3_span *spans, u32 count, struct i915n_check3_proof *proof)
{
	assert(rq && !start && bytes && batch == spans[0].vma && !spans[0].write);
	unsigned targets = 0;
	for (u32 j = 0; j < count; ++j) {
		assert(spans[j].vma->vm == rq->context->vm);
		if (spans[j].vma == target) {
			assert(spans[j].size == 12288 && spans[j].write);
			targets++;
		}
	}
	assert(targets == 1 && !proof->fence && !proof->store);
	range_checks++;
	printf("CPU shim matched %u pinned VMA ranges, %llu bytes. Emission refused.\n",
	    count, (unsigned long long)bytes);
	return -EOPNOTSUPP;
}
static void replay_iris(const char *path, struct i915_execbuffer eb, bool no_pages)
{
	struct i915n_check3 *c = &eb.i915->i915n.check3;
	/* Independent RAM cases. Keep borrowed pointers out of the next case. */
	struct i915n_check3 saved = *c;
	unsigned prior_checks = range_checks;
	struct drm_i915_gem_execbuffer2 a;
	struct drm_i915_gem_exec_object2 bos[512];
	struct drm_i915_gem_exec_fence signal;
	struct drm_syncobj prior = so;
	u32 target;
	unsigned int i;
	FILE *fp = fopen(path, "rb");

	assert(fp && fread(&target, sizeof(target), 1, fp) == 1 && target);
	assert(fread(&a, sizeof(a), 1, fp) == 1);
	assert(!a.buffers_ptr && !a.cliprects_ptr && a.buffer_count > 1 &&
	    a.buffer_count <= 512 && a.num_cliprects == 1 && a.rsvd1 <= UINT32_MAX);
	assert(fread(&signal, sizeof(signal), 1, fp) == 1 && signal.handle);
	assert(fread(bos, sizeof(*bos), a.buffer_count, fp) == a.buffer_count);
	u32 sizes[512];
	int trailer = fgetc(fp);
	if (trailer != EOF) {
		assert(ungetc(trailer, fp) == trailer);
		assert(fread(sizes, sizeof(*sizes), a.buffer_count, fp) == a.buffer_count);
	}
	assert(fgetc(fp) == EOF && !ferror(fp) && !fclose(fp));
	for (i = 1; i < a.buffer_count && bos[i].handle != target; ++i)
		continue;
	assert(i < a.buffer_count);

	so.id = signal.handle;
	c->session.last.handle = target;
	c->session.last.ctx_id = a.rsvd1;
	a.buffers_ptr = (uintptr_t)bos;
	a.cliprects_ptr = (uintptr_t)&signal;
	eb.args = &a;
	eb.exec = bos;
	assert(!eb.num_fences && !eb.fences && !eb.i915n_signal_handle);
	assert(!add_fence_array(&eb));
	assert(so.refs == 1 && eb.i915n_signal_handle == signal.handle);
	bos[i].flags ^= EXEC_OBJECT_WRITE;
	assert(i915n_check3_claim(&eb) == -EPERM && !c->signal_handle);
	bos[i].flags ^= EXEC_OBJECT_WRITE;
	assert(!i915n_check3_claim(&eb) && c->signal_handle == signal.handle);
	assert(i915n_check3_claim(&eb) == -EPERM);
	assert(!c->rq && !c->timeline && !verifications && !observations);
	printf("CPU shim Iris admission matched %u objects, %u bytes, one signal. "
	    "Wrong access and duplicate refused. No execution.\n",
	    a.buffer_count, a.batch_len);
	if (trailer != EOF) {
		struct drm_i915_gem_object gem[I915N_CHECK3_MAX_OBJECTS] = {0};
		struct i915_vma vma[I915N_CHECK3_MAX_OBJECTS] = {0};
		struct eb_vma ev[I915N_CHECK3_MAX_OBJECTS] = {0};
		struct i915n_check3_owner owner = *c->owner;
		struct i915_vma_resource resources[I915N_CHECK3_MAX_OBJECTS] = {0};
		struct dma_resv resv[I915N_CHECK3_MAX_OBJECTS] = {0};
		struct sg_table tables[I915N_CHECK3_MAX_OBJECTS] = {0};
		struct i915_vma_resource *previous = eb.requests[0]->batch_res;
		u32 total = 0, next = 0;
#ifdef I915N_SG_LIMIT
		const u32 capacity = I915N_SG_LIMIT;
#else
		const u32 capacity = 1024; /* host fixture budget on older source trees */
#endif

		assert(a.buffer_count <= I915N_CHECK3_MAX_OBJECTS);
		for (u32 j = 0; j < a.buffer_count; ++j) {
			struct drm_i915_gem_object *obj = j == i ? c->obj : &gem[j];
			assert(sizes[j] && (j != i || sizes[j] == obj->base.size));
			assert(!(sizes[j] & 4095) && (sizes[j] >> 12) <= capacity - total);
			total += sizes[j] >> 12;
			if (j != i) {
				obj->base = (struct drm_gem_object){ &eb.i915->drm, sizes[j], &resv[j] };
				obj->pins = obj->refs = 1;
				obj->mm.pages = &tables[j];
				if (!no_pages) {
					fixture_sg(&tables[j], sizes[j] >> 12, next);
					next += sizes[j] >> 12;
				}
			}
			/* Match the noncanonical kernel copy after eb_validate_vma. */
			bos[j].offset &= (1ULL << 48) - 1;
			resources[j] = (struct i915_vma_resource){
			    .vm = eb.requests[0]->context->vm, .start = bos[j].offset,
			    .vma_size = sizes[j], .bi.pages = obj->mm.pages };
			vma[j] = (struct i915_vma){ .vm = eb.requests[0]->context->vm,
			    .resource = &resources[j], .pages = no_pages ? NULL : obj->mm.pages,
			    .obj = obj, .size = sizes[j], .bound = true, .pinned = true,
			    .offset = bos[j].offset };
			ev[j] = (struct eb_vma){ &vma[j], &bos[j], bos[j].flags };
		}
		owner.verify = inspect_ranges;
		c->owner = &owner;
		eb.vma = eb.batches[0] = ev;
		eb.batch_len[0] = a.batch_len;
		eb.requests[0]->batch_res = &resources[0];
		int expected = no_pages ? -EIO : -EOPNOTSUPP;
		assert(i915n_check3_capture(&eb) == expected);
		assert(c->session.failed && c->session.primary == expected && !c->rq &&
		    !c->timeline && !c->emitted && !c->lock.held);
		assert(range_checks == prior_checks + (unsigned)!no_pages);
#ifdef I915N_SG_LIMIT
		assert(eb.i915n_npages == (no_pages ? 0 : total));
		printf("CPU shim replay: pages=%u missing=%u verify=%u capture=%d. No emission.\n",
		    eb.i915n_npages, no_pages, range_checks - prior_checks, expected);
#endif
		eb.requests[0]->batch_res = previous;
	}
	drm_syncobj_put(&so);
	free(eb.fences);
	so = prior;
	*c = saved;
}
