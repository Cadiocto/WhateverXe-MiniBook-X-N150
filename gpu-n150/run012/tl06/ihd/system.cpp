// Linux host only. Selected generated iHD code, actual A1 UAPI. No device access.
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <linux/types.h>
#include "uapi.h"

#define DRM_IOCTL_I915_QUERY 1
#define memclear(x) memset(&(x), 0, sizeof(x))
#define MOS_AllocAndZeroMemory(n) calloc(1, n)
#define MOS_SafeFreeMemory(p) free(p)
#define MOS_OS_ASSERTMESSAGE(...)
#define MOS_OS_ASSERT(x) assert(x)
#define mos_query_engines_count mos_bufmgr_query_engines_count

struct mos_bufmgr { unsigned dummy; };
struct mos_bufmgr_gem { mos_bufmgr base; int fd; };
// Only affected fields, deliberately narrow. This is not a media-driver ABI check.
struct MEDIA_SYSTEM_INFO {
    struct {
        unsigned NumberOfVDBoxEnabled : 4;
        struct { unsigned VDBoxEnableMask : 8; } Instances;
    } VDBoxInfo;
    struct { unsigned NumberOfVEBoxEnabled : 4; } VEBoxInfo;
};

static unsigned calls, fail_at, second, nengine;
static bool omit_vcs;
static unsigned ve_instance = 1;
static int drmIoctl(int fd, int request, drm_i915_query *query)
{
    assert(fd == 42 && request == DRM_IOCTL_I915_QUERY && query->num_items == 1);
    auto *item = reinterpret_cast<drm_i915_query_item *>(query->items_ptr);
    assert(item->query_id == DRM_I915_QUERY_ENGINE_INFO);
    if (++calls == fail_at) {
        item->length = -EIO; // successful ioctl with per-item error
        return 0;
    }
    const int bytes = sizeof(drm_i915_query_engine_info) + nengine * sizeof(drm_i915_engine_info);
    if (!item->data_ptr) {
        assert(item->length == 0);
        item->length = bytes;
        return 0;
    }
    assert(item->length == bytes);
    auto *reply = reinterpret_cast<drm_i915_query_engine_info *>(item->data_ptr);
    reply->num_engines = nengine;
    for (unsigned i = 0; i < nengine; ++i) {
        auto &ci = reply->engines[i].engine;
        ci.engine_class = i < 2 ? (omit_vcs ? I915_ENGINE_CLASS_RENDER : I915_ENGINE_CLASS_VIDEO)
                                : I915_ENGINE_CLASS_VIDEO_ENHANCE;
        ci.engine_instance = i == 1 ? second : i < 2 ? 0 : i == 3 ? ve_instance : i - 2;
    }
    return 0;
}

#include "source.h"

int main()
{
    mos_bufmgr_gem manager = {{}, 42};
    MEDIA_SYSTEM_INFO info = {};
    auto run = [&] { calls = 0; return mos_bufmgr_query_sys_engines(&manager.base, &info); };
    auto &vd = info.VDBoxInfo;
    auto &ve = info.VEBoxInfo;
    auto expect = [&](unsigned count, unsigned mask, unsigned enhance) {
        printf("VCS=%u, mask=0x%x, VECS=%u, ioctls=%u\n", unsigned(vd.NumberOfVDBoxEnabled),
               unsigned(vd.Instances.VDBoxEnableMask), unsigned(ve.NumberOfVEBoxEnabled), calls);
        assert(vd.NumberOfVDBoxEnabled == count && vd.Instances.VDBoxEnableMask == mask &&
               ve.NumberOfVEBoxEnabled == enhance);
    };
    nengine = 3;
    second = 2;
    vd.Instances.VDBoxEnableMask = 0x80;
    assert(run() == 0 && calls == (FIXED ? 2 : 6));
    expect(2, FIXED ? 5 : 0x85, 1);
    info = {};
    fail_at = FIXED ? 2 : 6;
    assert(run() == -ENODEV);
    expect(FIXED ? 0 : 2, FIXED ? 0 : 5, 0);
#if FIXED
    fail_at = 1;
    assert(run() == -ENODEV && calls == 1);
    expect(0, 0, 0);
    assert(mos_bufmgr_query_sys_engines(nullptr, &info) == -EINVAL);
    assert(mos_bufmgr_query_sys_engines(&manager.base, nullptr) == -EINVAL);
    fail_at = 0;
    assert(run() == 0 && calls == 2);
    expect(2, 5, 1);
    assert(run() == 0 && calls == 0);
    info = {};
    vd.NumberOfVDBoxEnabled = 1;
    vd.Instances.VDBoxEnableMask = 8;
    assert(run() == 0);
    expect(1, 8, 1);
    info = {};
    ve.NumberOfVEBoxEnabled = 4;
    assert(run() == 0);
    expect(2, 5, 4);
    info = {};
    vd.Instances.VDBoxEnableMask = 0x80;
    second = 0;
    assert(run() == -EIO);
    expect(0, 0x80, 0);
    second = 8;
    assert(run() == -EOVERFLOW);
    expect(0, 0x80, 0);
    second = 32;
    assert(run() == -EOVERFLOW);
    expect(0, 0x80, 0);
    second = 2;
    nengine = 4;
    ve_instance = 0;
    assert(run() == -EIO);
    expect(0, 0x80, 0);
    ve_instance = 32;
    assert(run() == -EOVERFLOW);
    expect(0, 0x80, 0);
    ve_instance = 1;
    nengine = 18;
    assert(run() == -EOVERFLOW);
    expect(0, 0x80, 0);
    nengine = 0;
    assert(run() == -ENODEV);
    expect(0, 0x80, 0);
    nengine = 2;
    assert(run() == 0);
    expect(2, 5, 0);
    info = {};
    vd.Instances.VDBoxEnableMask = 0x80;
    omit_vcs = true;
    nengine = 4;
    assert(run() == 0);
    expect(0, 0, 2);
    puts("PASS retry, cache, partial initialization, invalid replies, absent VCS/VECS");
#endif
}
