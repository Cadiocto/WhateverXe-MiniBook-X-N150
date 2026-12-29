/* SPDX-License-Identifier: MIT
 * Host-only bridge between two hash-checked Mesa NOOP archives and the
 * TL12 ioctl lifecycle. No command execution. Never use as an owner.
 */
#define LIMIT_BO I915N_CHECK3_MAX_OBJECTS
static struct drm_i915_gem_execbuffer2 shape;
static struct drm_i915_gem_exec_object2 bos[LIMIT_BO];
static struct drm_i915_gem_exec_fence sig;
static struct drm_i915_gem_object model[LIMIT_BO];
static struct i915_vma views[LIMIT_BO];
static struct eb_vma evs[LIMIT_BO];
static struct i915_vma_resource resources[LIMIT_BO];
static struct dma_resv reservations[LIMIT_BO];
static struct sg_table tables[LIMIT_BO];
static u32 commands[192], wa, fine, dest;
static struct intel_context different_ce;
static struct intel_timeline different_tl;
static struct i915_vma_resource different_res;
static void change_sg(const char *kind)
{
	struct scatterlist *f = tables[fine].sgl, *w = tables[wa].sgl;
	struct scatterlist *target = obj.mm.pages->sgl;
	struct sg_table *big = &tables[0];
	for (u32 j = 1; j < shape.buffer_count; j++)
		if (tables[j].nents > big->nents) big = &tables[j];
	assert(big->nents == 512);
	struct scatterlist *tail = big->sgl + big->nents - 1;
	if (!strcmp(kind,"dma")) f->addr = target[1].addr;
	if (!strcmp(kind,"pa")) w->page->pa = target[2].page->pa;
	if (!strcmp(kind,"va")) tail->page->va = target[0].page->va;
	if (!strcmp(kind,"service")) f->addr = w->addr;
	if (!strcmp(kind,"repeat")) tail->page = big->sgl->page;
	if (!strcmp(kind,"dma-move")) tail->addr += 0x1000000;
	if (!strcmp(kind,"pa-move")) tail->page->pa += 0x1000000;
	if (!strcmp(kind,"length")) tail->bytes = 0;
	if (!strcmp(kind,"count")) big->orig_nents--;
	if (!strcmp(kind,"last")) tail->last = false;
	if (!strcmp(kind,"early")) big->sgl->last = true;
	if (!strcmp(kind,"chain")) tail->chain = true;
	if (!strcmp(kind,"offset")) tail->offset = 1;
	if (!strcmp(kind,"missing")) tail->page = NULL;
	if (!strcmp(kind,"dma-zero")) tail->addr = 0;
	if (!strcmp(kind,"dma-upper")) tail->addr = 1ULL << 48;
	if (!strcmp(kind,"pa-upper")) tail->page->pa = 1ULL << 46;
	if (!strcmp(kind,"dma-align")) tail->addr |= 1;
	if (!strcmp(kind,"pa-align")) tail->page->pa |= 1;
	if (!strcmp(kind,"va-align")) tail->page->va |= 1;
	if (!strcmp(kind,"va-zero")) tail->page->va = 0;
	if (!strcmp(kind,"pa-zero")) tail->page->pa = 0;
	if (!strcmp(kind,"length-cpu")) tail->length = 4095;
	if (!strcmp(kind,"buffer")) tail->lkpi_buf = big;
	if (!strcmp(kind,"mapping")) big->lkpi_dma = big;
}

static void change_identity(struct i915_request *rq, const char *phase)
{
	if (strncmp(test, phase, strlen(phase))) return;
	const char *kind = test + strlen(phase);
	if (!strncmp(kind,"sg-",3)) change_sg(kind+3);
	if (!strcmp(kind,"client")) file.driver_priv = &other;
	if (!strcmp(kind,"holder")) ctx.file_priv = &other;
	if (!strcmp(kind,"both")) ctx.file_priv = file.driver_priv = &other;
	if (!strcmp(kind,"vm")) {
		ctx.vm = rq->context->vm = &other;
		for (u32 j = 0; j < shape.buffer_count; ++j)
			views[j].vm = resources[j].vm = &other;
	}
	different_ce = *rq->context;
	different_tl = *rq->timeline;
	if (!strcmp(kind,"context")) rq->context = &different_ce;
	if (!strcmp(kind,"gem")) rq->context->gem_context = NULL;
	if (!strcmp(kind,"timeline")) rq->timeline = &different_tl;
	if (!strcmp(kind,"queue")) rq->context->timeline = &different_tl;
	if (!strcmp(kind,"domain")) rq->timeline->fence_context++;
	if (!strcmp(kind,"batch")) {
		different_res = *rq->batch_res;
		rq->batch_res = &different_res;
	}
	if (!strcmp(kind,"resource")) {
		different_res = *views[fine].resource;
		views[fine].resource = &different_res;
	}
}

static struct sample {
	u32 index, offset, length;
	unsigned char data[768];
} samples[6];

static int read_window(struct drm_i915_gem_object *o, size_t off, void *block, size_t len)
{
	assert(o->pins && o->refs && len <= 64 && off + len <= o->base.size);
	if (scenario("read-fail")) return -EIO;
	for (unsigned j = 0; j < 6; j++) {
		struct sample *s = &samples[j];
		if (&model[s->index] != o || off < s->offset ||
		    off + len > s->offset + s->length) continue;
		memcpy(block, s->data + (off - s->offset), len);
		return 0;
	}
	return -ENODATA;
}

static void test_bits(void)
{
	unsigned rejected = 0;
	for (unsigned j = 0; j < 6; j++) {
		struct sample *s = &samples[j];
		unsigned bytes = j == 3 ? 112 : s->length;
		for (unsigned k = 0; k < bytes * 8; ++k) {
			s->data[k/8] ^= 1U << (k%8);
			assert(!i915n_iris_reference(state));
			s->data[k/8] ^= 1U << (k%8);
			rejected++;
		}
	}
	assert(i915n_iris_reference(state));
	printf("bit-rejections=%u ",rejected);
}

static u32 service_at(u32 pos, u32 value)
{
	assert(pos <= sizeof(commands)-24 && !(pos % 4));
	const u32 *p = &commands[pos / 4];
	assert(p[0] == 0x7a000004 && p[1] == 0x104000 && p[4] == value && !p[5]);
	u64 addr = (u64)p[2] | ((u64)p[3] << 32);
	for (u32 j = 1; j < shape.buffer_count; ++j)
		if (views[j].size == 4096 && addr == views[j].offset + (value ? 0 : 128))
			return j;
	abort();
}

static int model_verify(struct i915_request *rq, struct i915_vma *batch, u32 start,
    u64 len, struct i915_vma *target, const struct i915n_check3_span *spans,
    u32 count, struct i915n_check3_proof *proof)
{
	assert(rq && !start && len == sizeof(commands) && batch == views);
	assert(target == &views[dest] && count == shape.buffer_count);
	for (u32 i = 0; i < count; ++i)
		assert(spans[i].vma == &views[i] && spans[i].handle == bos[i].handle);
	proof->fine = (struct i915n_aux_write){ views[fine].offset, bos[fine].handle };
	proof->workaround = (struct i915n_aux_write){ views[wa].offset + 128, bos[wa].handle };
	/* The walker alone cannot authenticate its indirect code or store. */
	if (scenario("raw"))
		return -ENODATA;
	change_identity(rq, "verify-");
	proof->fence = 97;
	proof->store = target->offset + 1535 * 4; /* injected for the mock branch only */
	if (scenario("no-fine")) proof->fine.handle = 0;
	if (scenario("alias")) proof->fine.handle = proof->workaround.handle;
	if (scenario("straddle")) proof->fine.address += 4092;
	if (scenario("outside")) proof->workaround.address += 4096;
	if (scenario("wrong-word")) proof->store += 4;
	return 0;
}

static void load_shape(const char *path, struct i915_execbuffer *eb)
{
	u32 sizes[LIMIT_BO], next_page = 0;
	FILE *fp = fopen(path, "rb");
	assert(fp && fread(&fixture_target, sizeof(u32), 1, fp) == 1 && fixture_target);
	assert(fread(&shape, sizeof(shape), 1, fp) == 1);
	fixture_ctx = shape.rsvd1;
	assert(fixture_ctx && fixture_ctx == shape.rsvd1 && shape.buffer_count >= 4 &&
	    shape.buffer_count <= LIMIT_BO && shape.num_cliprects == 1 &&
	    !shape.buffers_ptr && !shape.cliprects_ptr && shape.batch_len == sizeof(commands));
	assert(fread(&sig, sizeof(sig), 1, fp) == 1 && sig.handle);
	so.id = fixture_signal = sig.handle;
	assert(fread(bos, sizeof(*bos), shape.buffer_count, fp) == shape.buffer_count);
	assert(fread(sizes, sizeof(*sizes), shape.buffer_count, fp) == shape.buffer_count);
	assert(fread(commands, sizeof(commands), 1, fp) == 1);
	assert(fgetc(fp) == EOF && !ferror(fp) && !fclose(fp));
	assert(commands[596/4] == 0x7105000d && commands[760/4] == 0x05000000);
	shape.buffers_ptr = (uintptr_t)bos;
	shape.cliprects_ptr = (uintptr_t)&sig;
	eb->args = &shape;
	eb->exec = bos;
	eb->vma = eb->batches[0] = evs;
	eb->batch_len[0] = shape.batch_len;
	for (u32 j = 0; j < shape.buffer_count; ++j) {
		struct drm_i915_gem_object *o = &model[j];
		if (bos[j].handle == fixture_target) {
			assert(j && !dest && sizes[j] == obj.base.size);
			dest = j;
			o = &obj;
		} else {
			o->base = (struct drm_gem_object){ &d.drm, sizes[j], &reservations[j] };
			o->refs = o->pins = 1;
			o->mm.pages = &tables[j];
			fixture_sg(&tables[j], sizes[j]/4096, next_page);
			next_page += sizes[j]/4096;
		}
		bos[j].offset &= (1ULL << 48) - 1;
		resources[j] = (struct i915_vma_resource){ .vm=&ctx, .start=bos[j].offset,
		    .vma_size=sizes[j], .bi.pages=o->mm.pages };
		views[j] = (struct i915_vma){ .vm=&ctx, .size=sizes[j], .bound=true,
		    .obj=o, .pinned=true, .offset=bos[j].offset, .resource=&resources[j],
		    .pages=o->mm.pages };
		evs[j] = (struct eb_vma){ &views[j], &bos[j], bos[j].flags };
	}
	eb->requests[0]->batch_res = views[0].resource;
	samples[0].length = sizeof(commands);
	memcpy(samples[0].data, commands, sizeof(commands));
	fp = fopen("windows", "rb");
	assert(fp);
	for (u32 j = 1; j < 6; j++) {
		struct sample *s = &samples[j];
		assert(fread(&s->index, 4, 1, fp) == 1 && s->index < shape.buffer_count);
		assert(fread(&s->offset, 4, 1, fp) == 1);
		assert(fread(&s->length, 4, 1, fp) == 1 && s->length <= sizeof(s->data));
		assert((u64)s->offset + s->length <= sizes[s->index]);
		assert(fread(s->data, s->length, 1, fp) == 1);
	}
	assert(fgetc(fp) == EOF && !ferror(fp) && !fclose(fp));
	if (scenario("bad-code")) samples[3].data[76] ^= 1;
	wa = service_at(64, 0);
	assert(wa == service_at(200, 0) && wa == service_at(404, 0) &&
	    wa == service_at(452, 0));
	fine = service_at(736, 1);
	assert(dest && fine != wa && fine != dest);
	if (scenario("readonly")) resources[fine].bi.readonly = true;
	if (scenario("extra")) {
		u32 j;
		for (j=1; j<shape.buffer_count && (bos[j].flags & EXEC_OBJECT_WRITE); ++j)
			continue;
		assert(j < shape.buffer_count);
		bos[j].flags |= EXEC_OBJECT_WRITE;
		evs[j].flags |= EXEC_OBJECT_WRITE;
	}
	if (scenario("foreign-device")) model[wa].base.dev = &other;
	if (scenario("same-resv")) model[fine].base.resv = model[wa].base.resv;
	if (scenario("foreign-target")) {
		model[dest] = obj;
		views[dest].obj = &model[dest];
	}
}

#ifdef I915N_SG_LIMIT
/* Exercise only the SG accounting helper. The larger scratch tables below
 * are artificial, never used to verify or emit the recorded command list. */
static void sg_budget(struct i915_execbuffer *eb)
{
	struct i915n_check3 *c = &eb->i915->i915n.check3;
	u32 saved = eb->i915n_npages;
	assert(saved == 725 && i915n_check3_sg(eb, false));
	u32 i = fine;
	struct sg_table old = tables[i];
	assert(old.nents == 1 && I915N_SG_LIMIT > saved);
	for (u32 n = I915N_SG_LIMIT-1; n <= I915N_SG_LIMIT+1; n++) {
		u32 count = n - saved + 1;
		fixture_sg(&tables[i], count, 1200);
		c->pinned[i].size = views[i].size = (u64)count << 12;
		eb->i915n_npages = 0;
		bool ok = i915n_check3_sg(eb, true);
		assert(ok == (n <= I915N_SG_LIMIT));
		assert(eb->i915n_npages == (ok ? n : 0));
		assert(i915n_check3_sg(eb, false) == ok);
	}
	tables[i] = old;
	c->pinned[i].size = views[i].size = 4096;
	assert(i915n_check3_sg(eb, true) && eb->i915n_npages == saved);
	assert(i915n_check3_sg(eb, false));
	printf("SG 725 -> 1023/1024 accepted, 1025 refused, 725 restored. ");
}
#endif

static bool replay_shape(struct i915_execbuffer *eb, struct i915_request *rq)
{
	assert(!i915n_check3_claim(eb) && i915n_check3_claim(eb) == -EPERM);
	if (!strncmp(test, "initial-sg-", 11)) change_sg(test+11);
	int ret = i915n_check3_capture(eb);
	int expected = scenario("raw") ? -ENODATA : scenario("foreign-target") ? -EPERM :
	    scenario("old") || scenario("no-fine") || scenario("alias") ||
	    scenario("straddle") || scenario("outside") || scenario("wrong-word") ||
	    scenario("readonly") || scenario("extra") || scenario("foreign-device") ||
	    scenario("same-resv") || scenario("bad-code") || scenario("read-fail") ||
	    !strncmp(test, "initial-sg-", 11) || !strncmp(test, "verify-", 7) ? -EIO : 0;
#ifdef PRIOR_IDENTITY
	if (!strncmp(test, "verify-", 7)) expected = 0;
#endif
#ifdef PRIOR_SG
	if (!strncmp(test, "verify-sg-", 10)) expected = 0;
#endif
	printf("CPU-only %s count=%u WA=%u fine=%u target=%u capture=%d ",
	    test, shape.buffer_count, wa, fine, dest, ret);
	assert(ret == expected);
	if (ret) {
		assert(state->session.failed && !state->rq && !state->emitted && !rq->refs);
		return false;
	}
	verifications++;
#ifdef I915N_SG_LIMIT
	if (scenario("sg-budget")) sg_budget(eb);
#endif
	if (scenario("all-bits")) test_bits();
	if (scenario("late-program")) samples[3].data[12] ^= 1;
	if (scenario("late-descriptor")) samples[2].data[16] ^= 1;
	if (scenario("late-write")) samples[0].data[744] ^= 8;
	if (scenario("late-sg")) views[wa].pages = &tables[0];
	if (scenario("late-resv")) model[fine].base.resv = &reservations[0];
	if (scenario("late-unpin")) views[0].pinned = false;
	if (scenario("late-object")) {
		model[dest] = model[fine];
		views[fine].obj = &model[dest];
	}
	change_identity(rq, "late-id-");
	if (!strncmp(test, "late-sg-", 8)) change_sg(test+8);
	ret = i915n_check3_preemit(eb, rq, views, sizeof(commands));
#ifdef PRIOR_SG
	if (!strncmp(test, "verify-sg-", 10) || !strncmp(test, "late-sg-", 8)) {
		assert(!ret && state->emitted);
		puts("prior model accepted SG change, stopping before completion");
		exit(0);
	}
#endif
#ifdef PRIOR_IDENTITY
	if (!strncmp(test, "late-id-", 8)) assert(!ret);
	else
#endif
		assert(ret == (!strncmp(test, "late-", 5) ? -EIO : 0));
	assert(state->emitted == !ret && !!state->session.failed == !!ret);
	printf("preemit=%d ", ret);
#ifdef PRIOR_IDENTITY
	if (!strncmp(test, "late-id-", 8) || !strncmp(test, "verify-", 7)) {
		assert(!ret && rq->refs == 1 && state->timeline->refs == 1);
		puts("prior model accepted, stop before synthetic completion");
		exit(0);
	}
#endif
	return !ret;
}
