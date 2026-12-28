/* SPDX-License-Identifier: MIT
 * CPU-only Paired headless. Keep the actual register definitions, postinstall,
 * gen2 IRQ setup and headless acknowledgment. Record writes in RAM.
 */
#include <drm/intel/intel_gmd_interrupt_regs.h>
#include "gt/intel_gt.h"
#include "i915_drv.h"
#include "i915_irq.h"
#define CHECK(v) do { if (!(v)) __builtin_trap(); } while (0)
#define SAME(a,b) (i915_mmio_reg_offset(a) == i915_mmio_reg_offset(b))
static struct drm_i915_private dev;
static struct intel_gt root;
static unsigned step;
static u32 ier, imr;
static void record(struct intel_uncore *u, i915_reg_t reg, u32 val)
{
	CHECK(u == &dev.uncore);
	if (step == 2 && SAME(reg, GEN11_GU_MISC_IER))
		ier = val;
	else if (step == 3 && SAME(reg, GEN11_GU_MISC_IMR))
		imr = val;
	else
		__builtin_trap();
	step++;
}
static void posted(struct intel_uncore *u, i915_reg_t reg)
{
	CHECK(u == &dev.uncore);
	CHECK((step == 4 && SAME(reg, GEN11_GU_MISC_IMR)) ||
	      (step == 6 && SAME(reg, GEN11_GFX_MSTR_IRQ)));
	step++;
}
void gen2_assert_iir_is_zero(struct intel_uncore *u, i915_reg_t reg)
{
	CHECK(step++ == 1 && u == &dev.uncore && SAME(reg, GEN11_GU_MISC_IIR));
}
#undef intel_uncore_posting_read
#define intel_uncore_posting_read posted
#define intel_uncore_write record
#define gen11_gt_irq_postinstall(gt) CHECK(step++ == 0 && (gt) == &root)
#define gen11_master_intr_enable(addr) CHECK(step++ == 5)
#include "gse.inc"

int main(void)
{
	dev.gt[0] = &root;
	root.uncore = &dev.uncore;
	for (unsigned j = 0; j < 3; ++j) {
		dev.i915n.check3.private_epoch = j == 2 ? ~(u64)0 : j;
		step = 0;
		ier = imr = 0xaaaaaaaa;
		CHECK(gen11_gu_misc_irq_ack(dev.display, GEN11_GU_MISC_IRQ) == 0);
		gen11_irq_postinstall(&dev);
		CHECK(step == 7 && imr == ~ier);
		CHECK(ier == (AFTER && j ? 0u : (u32)GEN11_GU_MISC_GSE));
	}
	return 0;
}
