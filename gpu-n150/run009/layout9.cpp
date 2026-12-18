// Memory-only LP64 model of the two commands. Never includes a syscall path.
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <drm.h>
#include <i915_drm.h>
static_assert(sizeof(drm_i915_getparam_t)==16 && offsetof(drm_i915_getparam_t,value)==8);
static_assert(sizeof(drm_i915_gem_create_ext_set_pat)==40 &&
              offsetof(drm_i915_gem_create_ext_set_pat,pat_index)==32 &&
              offsetof(drm_i915_gem_create_ext_set_pat,rsvd)==36);
static constexpr uint32_t gfx=static_cast<uint32_t>(DRM_IOCTL_I915_GETPARAM);
static constexpr uint32_t alt=static_cast<uint32_t>(
    DRM_IOWR((DRM_COMMAND_BASE + DRM_I915_GETPARAM), drm_i915_getparam_t));
static_assert(gfx==0x80106446U && alt==0xc0106446U);
static_assert(I915_GEM_CREATE_EXT_SET_PAT==2);

static bool transfer(uint32_t user,uint32_t table,int *dst,int *allowed) {
    if ((user&0xffffU)!=(table&0xffffU) || ((user>>16)&255)!=16 ||
        ((table>>16)&255)!=16 || !(user&table&0x80000000U))
        return false;
    drm_i915_getparam_t src={}, packet={};
    src.param=I915_PARAM_HAS_BSD;
    src.value=dst;
    std::memcpy(&packet,&src,16);
    if (!packet.value || packet.value!=allowed || packet.param!=I915_PARAM_HAS_BSD)
        return false;
    *packet.value=0x5a31; // sentinel in a known local object, not a device result
    if (user&table&0x40000000U)
        std::memcpy(&src,&packet,16);
    return src.value==allowed && src.param==I915_PARAM_HAS_BSD;
}
int main() {
    const uint32_t cmds[]={gfx,alt};
    int a=0, b=0;
    for (auto u:cmds) for (auto k:cmds) {
        a=0;
        if (!transfer(u,k,&a,&a) || a!=0x5a31) return 1;
        a=0;
        if (transfer(u^1,k,&a,&a) || transfer(u^256,k,&a,&a) ||
            transfer(u^65536,k,&a,&a) || transfer(u^0x80000000U,k,&a,&a) ||
            transfer(u,k,nullptr,&a) || transfer(u,k,&b,&a) || a || b) return 2;
        std::printf("MODEL %08x %08x 16 %u nested-local\n",u,k,(u&k&0x40000000U)?16U:0U);
    }
}
