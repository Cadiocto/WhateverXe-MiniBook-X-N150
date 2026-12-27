/* SPDX-License-Identifier: MIT
 * Linux test only. Replay a bounded userspace no-op shim record against the
 * actual admission code. No pointer in the serialized frame is trusted.
 * Optional per-object sizes are supplied by the shim at submit time.
 * The request and VMA bindings below are fixtures. No hardware commands. */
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
	printf("CPU shim matched %u pinned VMA ranges, %llu bytes. Emission refused.\n",
	    count, (unsigned long long)bytes);
	return -EOPNOTSUPP;
}
static void replay_iris(const char *path, struct i915_execbuffer eb)
{
	struct i915n_check3 *c = &eb.i915->i915n.check3;
	struct n150_check3_frame saved = c->session.last;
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
		const struct i915n_check3_owner *prior_owner = c->owner;
		struct i915n_check3_owner owner = *prior_owner;

		assert(a.buffer_count <= I915N_CHECK3_MAX_OBJECTS);
		for (u32 j = 0; j < a.buffer_count; ++j) {
			struct drm_i915_gem_object *obj = j == i ? c->obj : &gem[j];
			assert(sizes[j] && (j != i || sizes[j] == obj->base.size));
			obj->base.size = sizes[j];
			/* Match the noncanonical kernel copy after eb_validate_vma. */
			bos[j].offset &= (1ULL << 48) - 1;
			vma[j] = (struct i915_vma){ .vm = eb.requests[0]->context->vm,
			    .obj = obj, .size = sizes[j], .bound = true, .pinned = true,
			    .offset = bos[j].offset };
			ev[j] = (struct eb_vma){ &vma[j], &bos[j], bos[j].flags };
		}
		owner.verify = inspect_ranges;
		c->owner = &owner;
		eb.vma = eb.batches[0] = ev;
		eb.batch_len[0] = a.batch_len;
		assert(i915n_check3_capture(&eb) == -EOPNOTSUPP);
		assert(c->session.failed && !c->rq && !c->timeline);
		c->session.failed = 0;
		c->session.primary = 0;
		c->owner = prior_owner;
	}
	drm_syncobj_put(&so);
	free(eb.fences);
	so = prior;
	c->session.last = saved;
	c->signal_handle = 0;
}
