/* SPDX-License-Identifier: MIT
 * Additional constraint for the qualified Iris dispatch. Called only
 * after the owner has synchronized and frozen the backing objects. Never
 * substitutes for its grant or for revocation of writable CPU mappings.
 * No GL names, userspace pointers, unpinned reads or MMIO. Unknown command
 * layouts fail closed. Comparison only, these bytes are never submitted.
 */
#include "i915n_iris_ref.inc"

static u64 c3_ref_address(const u32 *p)
{
	return (u64)p[0] | ((u64)(p[1] & 0xffffU) << 32);
}

static bool c3_read_equal(const struct i915n_check3_span *spans, u32 count,
			  u64 address, const u32 *reference, u32 bytes)
{
	u32 i, offset, actual[16];

	for (i = 0; i < count; ++i) {
		const struct i915n_check3_span *s = &spans[i];
		struct drm_i915_gem_object *o;
		u64 off;

		if (address < s->start || address - s->start >= s->size)
			continue;
		off = address - s->start;
		o = s->vma->obj;
		if (s->write || !o || !i915_gem_object_has_pinned_pages(o) ||
		    !i915_gem_object_is_shmem(o) || i915_gem_object_is_userptr(o) ||
		    !i915_gem_object_has_struct_page(o) || o->base.size != s->size ||
		    !bytes || (bytes & 3) || bytes > s->size - off ||
		    bytes > 4096 - (off & 4095))
			return false;
		for (offset = 0; offset < bytes; offset += sizeof(actual)) {
			u32 n = bytes - offset;
			u32 k;

			if (n > sizeof(actual))
				n = sizeof(actual);
			if (i915_gem_object_read_from_page(o, off + offset, actual, n))
				return false;
			for (k = 0; k < n / sizeof(u32); ++k)
				if (actual[k] != reference[offset / sizeof(u32) + k])
					return false;
		}
		return true;
	}
	return false;
}

/* Called under the execbuffer locks both during capture and just before
 * BB_START. Resolve the chain via PPGTT intervals, not a BO count or an
 * index learned from the shim. This reference fixes the state layout,
 * ISA and GVA values of one qualified Mesa build. */
static bool i915n_iris_reference(const struct i915n_check3 *c)
{
	const struct i915n_check3_span *sp = c->pinned;
	const u32 *b = c3_ref_batch, *sba = b + 88 / 4;
	u64 dynamic = c3_ref_address(sba + 6) & ~4095ULL;
	u64 program = c3_ref_address(sba + 10) & ~4095ULL;
	u64 surface = c3_ref_address(sba + 4) & ~4095ULL;
	u64 pool = c3_ref_address(b + 340 / 4) & ~4095ULL;
	u64 slot = pool + ((u64)(c3_ref_desc[4] & 0xffe0U) << 3);
	u64 base = c3_ref_address(c3_ref_surface + 8);
	u32 n = c->count;

	/* Four identical PIPE_CONTROL writes, then the separate fine fence.
	 * The exact SIMD8 shader performs BTI0 load/XOR/store at byte 2044.
	 * The dispatch masks, raw surface size and all command bits are fixed. */
	return c->batch_bytes == sizeof(c3_ref_batch) &&
	       c->workaround.address == c3_ref_address(b + 72 / 4) &&
	       c->fine.address == c3_ref_address(b + 744 / 4) &&
	       c->store == base + c3_ref_eu[3] && c3_ref_eu[3] == 2044 &&
	       c3_ref_eu[19] == 0x9e3779b9 &&
	       c3_read_equal(sp, n, sp[0].start, b, sizeof(c3_ref_batch)) &&
	       c3_read_equal(sp, n, dynamic + b[576 / 4], c3_ref_curbe,
			     sizeof(c3_ref_curbe)) &&
	       c3_read_equal(sp, n, dynamic + b[592 / 4], c3_ref_desc,
			     sizeof(c3_ref_desc)) &&
	       c3_read_equal(sp, n, program + c3_ref_address(c3_ref_desc),
			     c3_ref_eu, sizeof(c3_ref_eu)) &&
	       c3_read_equal(sp, n, slot, c3_ref_table, sizeof(c3_ref_table)) &&
	       c3_read_equal(sp, n, surface + c3_ref_table[0], c3_ref_surface,
			     sizeof(c3_ref_surface));
}
