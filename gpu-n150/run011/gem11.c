/* Memory-only C ABI fixture. No driver, file descriptor, hardware or OS entry. */
#include <assert.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint32_t u32;
typedef uint64_t u64;
enum fault { OK, COPYIN, ALLOC, INIT, HANDLE, COPYOUT, PLACEMENTS };
static enum fault fault;
static unsigned allocs,freed,puts_count,flushes,calls,reads;
struct drm_i915_gem_create { u64 size; u32 handle,pad; };
_Static_assert(sizeof(struct drm_i915_gem_create)==16 && offsetof(struct drm_i915_gem_create,handle)==8,"ABI");
struct intel_memory_region;
struct drm_i915_private {struct {struct intel_memory_region *regions[2];} mm;};
struct drm_device {struct drm_i915_private gpu;};
struct drm_gem_object {u64 size;};
struct drm_i915_gem_object {
    struct drm_gem_object base;
    struct {struct intel_memory_region **placements;unsigned n_placements;} mm;
    unsigned flags,refs;
};
struct drm_file {struct drm_i915_gem_object *slot;};
struct ops {int (*init_object)(struct intel_memory_region *,struct drm_i915_gem_object *,u64,u64,u64,unsigned);};
struct intel_memory_region {struct drm_i915_private *i915;u32 min_page_size,id;struct ops *ops;};
#define to_i915(d) (&(d)->gpu)
#define GEM_BUG_ON(x) assert(!(x))
#define is_power_of_2(x) ((x) && !((x)&((x)-1)))
#define max_t(t,a,b) ((t)(a)>(t)(b)?(t)(a):(t)(b))
#define round_up(x,n) ((((x)-1)|((u64)(n)-1))+1)
#define PAGE_SIZE 4096
#define IS_ALIGNED(x,n) (!((x)% (n)))
#define INTEL_MEMORY_SYSTEM 0
#define I915_BO_ALLOC_USER 1u
#define I915_BO_INVALID_OFFSET UINT64_MAX
#define ERR_PTR(n) ((void *)(intptr_t)(n))
#define IS_ERR(p) ((uintptr_t)(p)>=(uintptr_t)-4095)
#define PTR_ERR(p) ((int)(intptr_t)(p))
#define kmalloc_objs(t,n) (fault==PLACEMENTS?NULL:calloc(n,sizeof(t)))
#define kfree free
#define trace_i915_gem_object_create(p) assert((p)->refs==1)
static void i915_gem_flush_free_objects(struct drm_i915_private *dev){assert(dev);++flushes;}
static int i915_gem_object_size_2big(u64 n){return n>UINT64_C(0x80000000);}
static struct intel_memory_region *intel_memory_region_by_type(struct drm_i915_private *dev,int id){
    assert(id==0);return dev->mm.regions[id];
}
static struct drm_i915_gem_object *i915_gem_object_alloc(void){
    if(fault==ALLOC)return NULL;
    struct drm_i915_gem_object *o=calloc(1,sizeof *o);
    assert(o);o->refs=1;++allocs;return o;
}
static void i915_gem_object_free(struct drm_i915_gem_object *o){++freed;free(o);}
static int init(struct intel_memory_region *m,struct drm_i915_gem_object *o,u64 offset,u64 size,u64 start,unsigned flags){
    assert(o->mm.placements[0]==m && offset==UINT64_MAX && !start && flags==I915_BO_ALLOC_USER);
    if(fault==INIT)return -ENOMEM;
    o->base.size=size;o->flags=flags;return 0;
}
static int drm_gem_handle_create(struct drm_file *file,struct drm_gem_object *base,u32 *id){
    struct drm_i915_gem_object *o=(void *)base;
    assert(o->refs==1);
    if(fault==HANDLE || file->slot)return -ENOSPC;
    file->slot=o;++o->refs;*id=41;return 0;
}
static void i915_gem_object_put(struct drm_i915_gem_object *o){
    assert(o->refs);++puts_count;
    if(--o->refs==0){
        if(o->mm.n_placements>1)free(o->mm.placements);
        i915_gem_object_free(o);
    }
}
#include "create.inc"

static void close_file(struct drm_file *file){
    if(file->slot)i915_gem_object_put(file->slot);
    file->slot=NULL;
}
static int execute(struct drm_device *dev,struct drm_file *file,u32 command,struct drm_i915_gem_create *user){
    struct drm_i915_gem_create args={0};
    if(command!=0xc010645bU)return -ENOTTY; /* limited to this exact K02 row */
    if(fault==COPYIN)return -EFAULT;
    memcpy(&args,user,sizeof args);
    ++calls;
    int rc=i915_gem_create_ioctl(dev,&args,file);
    if(rc)return rc;
    if(fault==COPYOUT)return -EFAULT;
    memcpy(user,&args,sizeof args);return 0;
}
static void one(struct drm_device *dev,enum fault fail,u64 size,int want){
    struct drm_file a={0},b={0};
    struct drm_i915_gem_create packet={size,0,0};
    fault=fail;
    unsigned before=calls;
    int rc=execute(dev,&a,0xc010645bU,&packet);
    assert(rc==want && calls==before+(fail!=COPYIN));
    if(!rc){
        ++reads;
        assert(packet.handle==41 && a.slot && a.slot->refs==1);
        assert(a.slot->base.size==packet.size && packet.size==(size+4095)/4096*4096);
        assert(a.slot->mm.placements==dev->gpu.mm.regions);
    }else{
        assert(packet.handle==0 && packet.size==size);
        assert((a.slot!=NULL)==(fail==COPYOUT));
    }
    close_file(&b);
    if(a.slot)assert(a.slot->refs==1);
    close_file(&a);close_file(&a);
    assert(!a.slot && allocs==freed);
}
int main(void){
    struct drm_device dev={0};
    struct ops ops={init};
    struct intel_memory_region a={&dev.gpu,4096,0,&ops},b={&dev.gpu,65536,1,&ops};
    dev.gpu.mm.regions[0]=&a;dev.gpu.mm.regions[1]=&b;
    struct drm_file file={0};
    assert(execute(&dev,&file,0xc0106446U,NULL)==-ENOTTY && !calls);
    const int errors[]={0,-EFAULT,-ENOMEM,-ENOMEM,-ENOSPC,-EFAULT};
    for(unsigned n=0;n<128;++n)for(int f=OK;f<=COPYOUT;++f)
        one(&dev,(enum fault)f,1+(u64)n*4095,errors[f]);
    one(&dev,OK,0,-EINVAL);
    one(&dev,OK,UINT64_MAX,-EINVAL);
    one(&dev,OK,UINT64_C(0x80000001),-E2BIG);
    for(int f=0;f<3;++f){
        fault=f==0?PLACEMENTS:(f==1?INIT:OK);
        struct drm_i915_gem_object *o=__i915_gem_object_create_user(&dev.gpu,8193,dev.gpu.mm.regions,2);
        if(f<2)assert(IS_ERR(o) && PTR_ERR(o)==-ENOMEM);
        else{assert(!IS_ERR(o) && o->base.size==65536);i915_gem_object_put(o);}
        assert(allocs==freed);
    }
    assert(reads==128 && calls==643 && flushes==646 && allocs==515 && puts_count==641);
    printf("GEM_CREATE 0xc010645b calls=%u reads=%u alloc=%u free=%u put=%u copyout-held-until-close=128 PASS\n",
           calls,reads,allocs,freed,puts_count);
    return 0;
}
