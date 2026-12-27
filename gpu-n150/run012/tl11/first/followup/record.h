/* SPDX-License-Identifier: MIT
 * Linux test only. Replay a bounded userspace no-op shim record against the
 * actual admission code. No pointer in the serialized frame is trusted.
 * This stops before request creation, emission and hardware execution. */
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
	drm_syncobj_put(&so);
	free(eb.fences);
	so = prior;
	c->session.last = saved;
	c->signal_handle = 0;
}
