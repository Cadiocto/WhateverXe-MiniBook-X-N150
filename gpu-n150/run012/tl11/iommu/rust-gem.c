/* Host RAM only. Real Rust facade, one held DevInfo, no kernel driver. */
#include <linux/device.h>
#include <linux/pci.h>
#include <linux/dma-buf.h>
#include <linux/fs.h>
#include <linux/mutex.h>
#include <drm/drm_device.h>
#include <drm/drm_drv.h>
#include <drm/drm_gem.h>
#include "lkpi_internal.h"

extern void assert_held(void);
extern int puts(const char *);
extern void abort(void);
#define CHECK(x) do { if (!(x)) { printf("FAIL %d %s\n",__LINE__,#x); abort(); } } while (0)
static struct drm_driver driver = {
    DRM_FACADE_DRIVER_VERSION,
    .name="i915",.desc="Host ABI",.major=1,
    .driver_features=DRIVER_GEM|DRIVER_RENDER|DRIVER_ATOMIC|DRIVER_MODESET|
        DRIVER_SYNCOBJ|DRIVER_SYNCOBJ_TIMELINE
};
static struct drm_gem_object obj;
static int released;
static void done(struct drm_gem_object *o){CHECK(o==&obj && !released++);}
static ddi_umem_cookie_t unmappable(struct drm_gem_object *o){CHECK(o==&obj);return NULL;}
static const struct drm_gem_object_funcs ops = {
    .free=done,.illumos_umem=unmappable
};
uint64_t marker,foreign;
int ordinary,failtask;
struct allocation { uint64_t header; struct drm_device drm; uint64_t tail; };
static struct device parent;
#define DIP ((dev_info_t*)&marker)
int main(int argc, char **argv)
{
    CHECK(argc==2);
    ordinary=argv[1][0]=='o';
    failtask=argv[1][0]=='f';
    struct allocation *a = __drm_dev_alloc(DIP,&driver,sizeof(*a),offsetof(struct allocation,drm));
    CHECK(!IS_ERR_OR_NULL(a) && !a->header && !a->tail);
    a->header=1;
    a->tail=2;
    struct drm_device *dev=&a->drm;
    CHECK(!dev->registered);
    dev->dev=dev->dma_dev=&parent;
    if(ordinary) {
        CHECK(!(drm_dev_register)(dev,0));
        CHECK(dev->registered && dev->primary && dev->render && dev->vma_offset_manager);
        CHECK(dev->primary->index==0 && dev->render->index==128);
        assert_held();
        puts("PASS Rust DRM ordinary control registers card0 and renderD128");
        return 0;
    }
    CHECK(drm_illumos_npe_register(dev,(void*)&foreign)==(argv[1][0]=='s' ? -ENODEV : -EINVAL));
    CHECK(!dev->registered && !dev->primary && !dev->render);
    if(argv[1][0]=='s') {
        CHECK(drm_illumos_npe_register(dev,DIP)==-ENODEV && !dev->registered);
        puts("PASS Rust DRM stock private registration denied");
        return 0;
    }
    if(failtask){
        CHECK(drm_illumos_npe_register(dev,DIP)==-EINVAL);
        CHECK((drm_dev_register)(dev,0)==-EINVAL);
        CHECK(!dev->registered && !dev->primary && !dev->render);
        assert_held();
        puts("PASS Rust DRM task queue refusal prevents public fallback");
        return 0;
    }
    CHECK(!drm_illumos_npe_register(dev,DIP));
    CHECK(dev->registered && !dev->primary && !dev->render && !dev->vma_offset_manager);
    CHECK(!(dev->driver_features & (DRIVER_RENDER|DRIVER_ATOMIC|DRIVER_MODESET)));
    CHECK(drm_illumos_npe_register(dev,DIP)==-EBUSY);
    obj.funcs=&ops;
    CHECK(drm_illumos_gem_private_init(dev,&obj,4095)==-EINVAL);
    CHECK(drm_gem_object_init(dev,&obj,12288)==-ENODEV);
    CHECK(drm_gem_private_object_init(dev,&obj,12288)==-ENODEV);
    CHECK(!drm_illumos_gem_private_init(dev,&obj,12288));
    CHECK(drm_gem_create_mmap_offset(&obj)==-ENODEV);
    CHECK(obj.size==12288 && obj.dev==dev && obj.resv==&obj._resv);
    CHECK(kref_read(&obj.refcount)==1 && !obj.name && !obj.handle_count);
    CHECK(!obj.filp && !obj.import_attach && !obj.vma_node.vm_node.size);
    CHECK(!released && drm_illumos_gem_private_ready(&obj));
    CHECK(drm_illumos_gem_private_finish(&obj));
    drm_gem_object_put(&obj);
    CHECK(released==1 && !drm_illumos_gem_private_ready(&obj));
    CHECK(!drm_illumos_gem_private_finish(&obj));
    CHECK(drm_illumos_gem_private_ready(&obj) && drm_illumos_gem_private_finish(&obj));
    CHECK(released==1 && a->header==1 && a->tail==2);
    assert_held();
    puts("PASS Rust DRM private registration and GEM 12288, no public DMA, mmap, minors, kstats or sync registry, one last put and finish");
    return 0;
}
