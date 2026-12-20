/* Host-only adapters for the pinned i915_getparam_ioctl and ext_set_pat.
 * All device fields and callbacks are synthetic, including engine presence. */
#ifdef NDEBUG
#error assertions required
#endif
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
typedef uint32_t __u32;
typedef uint64_t __u64;
typedef int32_t __s32;
#define __user
#include "upstream/params.h"
_Static_assert(sizeof(drm_i915_getparam_t)==16 && offsetof(drm_i915_getparam_t,value)==8,"LP64");
_Static_assert(sizeof(struct drm_i915_gem_create_ext_set_pat)==40,"PAT");
struct intel_display { int overlay; };
struct pci_dev { uint16_t device; uint8_t revision; };
struct drm_i915_private;
struct drm_device {struct drm_i915_private *priv; struct pci_dev *dev;};
struct drm_file {int unused;};
struct sseu_dev_info {int subslices, eu_total, min_eu_in_pool, slice_mask, submask;};
struct gt {
    struct {struct sseu_dev_info sseu;} info;
    struct {int num_fences;} *ggtt;
    struct {int huc,guc;} uc;
    int clock_frequency;
};
struct drm_i915_private {
    struct intel_display *display;
    struct gt gt,*media_gt;
    struct {int scheduler;} caps;
    struct {int enable_hangcheck;} params;
    int engine[3][2],pxp,version,has_coherent_ggtt;
    unsigned max_pat_index;
};
struct create_ext {struct drm_i915_private *i915; unsigned pat_index;};
#define to_i915(d) ((d)->priv)
#define to_pci_dev(d) (d)
#define to_gt(d) (&(d)->gt)
#define INTEL_INFO(d) (d)
#define intel_overlay_available(d) ((d)->overlay)
enum {I915_ENGINE_CLASS_VIDEO,I915_ENGINE_CLASS_COPY,I915_ENGINE_CLASS_VIDEO_ENHANCE};
#define intel_engine_lookup_user(i,k,n) ((i)->engine[k][n])
#define HAS_LLC(i) 0
#define HAS_WT(i) 0
#define INTEL_PPGTT(i) 3
#define HAS_SECURE_BATCHES(i) 0
#define capable(x) 0
#define i915_cmd_parser_get_version(i) 10
#define intel_sseu_subslice_total(s) ((s)->subslices)
#define intel_has_gpu_reset(g) 1
#define intel_has_reset_engine(g) 1
#define HAS_POOLED_EU(i) 0
#define intel_huc_check_status(h) (*(h))
#define intel_pxp_get_readiness_status(x,n) (x)
#define i915_gem_mmap_gtt_version() 4
#define intel_uc_uses_guc_submission(u) ((u)->guc)
#define intel_engines_has_context_isolation(i) 1
#define GRAPHICS_VER_FULL(i) ((i)->version)
#define IP_VER(a,b) ((a)*100+(b))
#define intel_sseu_get_hsw_subslices(s,n) ((s)->submask)
#define i915_perf_ioctl_version(i) 7
#define i915_perf_oa_timestamp_frequency(i) 12000000
#define drm_dbg(...) ((void)0)
#define BUILD_BUG_ON(x) _Static_assert(!(x),"unexpected layout")
#define offsetofend(t,f) (offsetof(t,f)+sizeof(((t*)0)->f))

static int cell,writes,reads;
static struct drm_i915_gem_create_ext_set_pat ext;
static int put_user(int n,int *p) {
    ++writes;
    if (p!=&cell) return -EFAULT;
    *p=n;
    return 0;
}
static int copy_from_user(void *p,const void *q,size_t len) {
    ++reads;
    if (q!=&ext.base || len!=sizeof(ext)) return 1;
    memcpy(p,q,len);
    return 0;
}
#include "handlers.inc"

static struct drm_i915_private dev;
static struct pci_dev pci={.device=0x46d4};
static struct drm_device drm={&dev,&pci};
/* Staged copy in/out. A failed outer copy must invalidate a nested result,
 * even if its userspace destination already contains the expected value. */
static int query(int id,int in,int inner,int out,int *answer){
    cell=-9999;
    writes=0;
    drm_i915_getparam_t args={id,inner?&cell:NULL};
    if (!in) return -EFAULT;
    int rc=i915_getparam_ioctl(&drm,&args,NULL);
    if (rc) return rc;
    if (!out) return -EFAULT;
    *answer=cell;
    return 0;
}

int main(void){
    static struct intel_display display;
    dev.display=&display;
    dev.gt.ggtt=&(__typeof__(*dev.gt.ggtt)){.num_fences=16};
    dev.version=IP_VER(12,0);
    dev.engine[I915_ENGINE_CLASS_COPY][0]=1;
    dev.engine[I915_ENGINE_CLASS_VIDEO][0]=1;
    dev.gt.info.sseu=(struct sseu_dev_info){2,16,0,1,3};
    dev.gt.clock_frequency=19200000;
    dev.caps.scheduler=I915_SCHEDULER_CAP_SEMAPHORES;
    dev.params.enable_hangcheck=1;
    const int expected[60]={0,0,0,0,0x46d4,1,16,0,1,1,
        1,1,1,1,0,1,1,0,3,1, 1,1,0,0,1,1,1,0,10,1,
        1,0,0,2,16,2,0,1,0,0, 4,8,0,1,1,1,1,3,1,1,
        1,19200000,0,1,7,1,1,12000000,0,-EINVAL};
    for (int id=0;id<=60;id++) for (int bits=0;bits<8;bits++) {
        int invalid=(id==0 || id==60)?-EINVAL:(id<4 || id==14)?-ENODEV:0;
        int in=bits&1,inner=bits&2,out=bits&4;
        int answer=-9000;
        int want=!in?-EFAULT:invalid?invalid:(!inner || !out)?-EFAULT:0;
        assert(query(id,in,inner,out,&answer)==want);
        assert(writes==!!(in && !invalid));
        assert(cell==(in && inner && !invalid?expected[id]:-9999));
        assert(answer==(want?-9000:expected[id]));
    }
    int ans=0;
    dev.gt.info.sseu=(struct sseu_dev_info){0};
    for (int i=0;i<4;i++) {
        int key[]={I915_PARAM_SLICE_MASK,I915_PARAM_SUBSLICE_MASK,I915_PARAM_EU_TOTAL,I915_PARAM_SUBSLICE_TOTAL};
        assert(query(key[i],1,1,1,&ans)==-ENODEV && writes==0);
    }
    dev.media_gt=&(struct gt){.uc.huc=-EIO};
    dev.pxp=-EAGAIN;
    assert(query(I915_PARAM_HUC_STATUS,1,1,1,&ans)==-EIO && !writes);
    assert(query(I915_PARAM_PXP_STATUS,1,1,1,&ans)==-EAGAIN && !writes);
    dev.gt.uc.guc=1;
    assert(!query(I915_PARAM_HAS_CONTEXT_FREQ_HINT,1,1,1,&ans) && ans==1);
    struct create_ext record={&dev,0xffff};
    dev.max_pat_index=3;
    for (int ip=1200;ip<1270;ip++){
        dev.version=ip;
        assert(ext_set_pat(NULL,&record)==-ENODEV && reads==0);
        assert(ext_set_pat(&ext.base,&record)==-ENODEV && reads==0 && record.pat_index==0xffff);
    }
    dev.version=1270;
    assert(query(I915_PARAM_SLICE_MASK,1,1,1,&ans)==-EINVAL && !writes);
    assert(ext_set_pat(NULL,&record)==-EFAULT && reads==1);
    ext.pat_index=4;
    assert(ext_set_pat(&ext.base,&record)==-EINVAL && record.pat_index==0xffff);
    ext.pat_index=3;
    assert(!ext_set_pat(&ext.base,&record) && record.pat_index==3 && reads==3);
    puts("GETPARAM 59 ids + 2 unknown x 8 copy paths, 8 state controls. SET_PAT 140 refusals before copy + 3 boundary controls. Synthetic PASS");
}
