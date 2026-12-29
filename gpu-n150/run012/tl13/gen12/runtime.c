/* SPDX-License-Identifier: MIT
 * Compile i915 types, PCI IDs, prepare, preflight and runtime unchanged.
 * The lock, platform reservation and callbacks below are fixtures. */
#include "i915_pci.c"
#include "prefix.inc"
#define CHECK(v) do { if (!(v)) __builtin_trap(); } while (0)
static struct drm_i915_private dev;
static struct pci_dev pci;
static int scenario, offers, checks, locks;
/* No threads in this fixture. Check the actual LinuxKPI lock address. */
void (mutex_init)(kmutex_t *m, char *name, kmutex_type_t kind, void *arg)
{
	CHECK(m==&dev.i915n.defer_lock.rlock && !name && kind==MUTEX_DRIVER && !arg);
	CHECK(++locks==1);
}
static int begin(struct drm_file *f, struct i915_gem_context *ctx, const u32 *id,
		 struct n150_c3_grant *g) { __builtin_trap(); }
static bool valid(struct drm_file *f, const struct n150_c3_grant *g) { __builtin_trap(); }
static int arm(struct drm_i915_gem_object *o, struct n150_c3_binding *b) { __builtin_trap(); }
static int verify(struct i915_request *r, struct i915_vma *v, u32 x, u64 n,
		  struct i915_vma *w, const struct i915n_check3_span *s, u32 y,
		  struct i915n_check3_proof *p) { __builtin_trap(); }
static int observe(struct i915_request *r, struct drm_i915_gem_object *o,
		   struct n150_c3_engine *e) { __builtin_trap(); }
int lkpi_npe_probe_epoch(struct drm_device *d, bool claimed, uint64_t *epoch)
{
	CHECK(d == &dev.drm && !claimed && !d->primary && !d->render);
	++checks;
	*epoch = (scenario==9 && checks==4) ? 78 : 77;
	if (checks==4 && scenario==10)
		return -EBUSY;
	if (checks==4 && scenario==11)
		return 1;
	return 0;
}
const struct i915n_check3_owner *
lkpi_npe_probe_owner(struct drm_device *drm, bool claimed, uint64_t epoch, bool commit)
{
	static const struct i915n_check3_owner ops = { begin,valid,arm,verify,observe };
	u64 seen=0;
	CHECK(!commit && !claimed && ++offers==1);
	CHECK(!lkpi_npe_probe_epoch(drm,claimed,&seen) && epoch==seen);
	return &ops;
}
int inspect(int updated)
{
	const struct intel_device_info *matched=NULL;
	for (unsigned j=0;j<ARRAY_SIZE(pciidlist)-1;j++)
		if (pciidlist[j].device==0x46d4) {
			CHECK(!matched && pciidlist[j].vendor==0x8086);
			matched=(const struct intel_device_info *)pciidlist[j].driver_data;
		}
	CHECK(matched==&adl_p_info);
	for (scenario=0;scenario<=11;scenario++) {
		struct intel_device_info info=*matched;
		struct intel_runtime_info *rt=RUNTIME_INFO(&dev);
		struct i915n_check3 *c=&dev.i915n.check3;
		memset(&dev,0,sizeof(dev));
		memset(&pci,0,sizeof(pci));
		pci.vendor=0x8086;
		pci.device=0x46d4;
		pci.subsystem_vendor=0x1e50;
		pci.subsystem_device=0x8039;
		pci.bus=&pci.lkpi_bus;
		pci.devfn=0x10;
		pci.class=PCI_BASE_CLASS_DISPLAY << 16;
		dev.drm.dev=&pci.dev;
		pci_set_drvdata(&pci,&dev.drm);
		dev.drm.registered=true;
		dev.params.enable_guc=-1;
		locks=checks=offers=0;
		switch (scenario) {
		case 1: info.platform_engine_mask &= ~BIT(RCS0); break;
		case 2: info.has_gmd_id=true; break;
		case 3: info.dma_mask_size=40; break;
		}
		intel_device_info_driver_create(&dev,pci.device,&info);
		switch (scenario) {
		case 4: rt->ppgtt_size--; break;
		case 5: rt->ppgtt_type=INTEL_PPGTT_NONE; break;
		case 6: rt->page_sizes &= ~I915_GTT_PAGE_SIZE_4K; break;
		case 7: rt->step.graphics_step=STEP_B0; break;
		case 8: rt->step.media_step=STEP_B0; break;
		}
		int ret=i915n_adln_preflight(&dev,&pci);
		CHECK(locks==1 && offers==1 && !c->owner && !c->i915 && !c->prepared);
		CHECK(!c->installed.begin && !c->installed.observe && !c->private_epoch);
		CHECK(dev.params.enable_guc==-1 && dev.i915n.phase==I915N_NEW);
		if (!updated || (scenario>0 && scenario<=8)) {
			CHECK(ret==(updated?-EOPNOTSUPP:0) && checks==3);
			CHECK(rt->step.graphics_step==(scenario==7?STEP_B0:STEP_NONE));
			CHECK(rt->step.media_step==(scenario==8?STEP_B0:STEP_NONE));
		} else {
			CHECK(checks==4 && ret==(scenario==0?0:scenario==10?-EBUSY:-EIO));
			CHECK(INTEL_GRAPHICS_STEP(&dev)==STEP_A0 && INTEL_MEDIA_STEP(&dev)==STEP_A0);
			CHECK(rt->media.ip.ver==12 && rt->graphics.ip.ver==12);
			CHECK(rt->media.ip.rel==rt->graphics.ip.rel);
		}
	}
	return 0;
}
