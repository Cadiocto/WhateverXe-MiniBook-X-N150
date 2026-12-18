// Compile only. Exercise native declarations and ioctl layout without a client.
#if !defined(__sun) || defined(__linux__) || defined(LINUX)
#error Unexpected OS definition
#endif
#include <stdlib.h>
#include <stddef.h>
#include <drm.h>
#include <i915_drm.h>
static_assert(sizeof(drm_handle_t)==8);
static_assert(sizeof(drm_i915_gem_create)==16);
static_assert(offsetof(drm_i915_gem_create, handle)==8);
static_assert(sizeof(drm_i915_gem_mmap_offset)==32);
static_assert(sizeof(drm_i915_gem_exec_object2)==56);
static_assert(sizeof(drm_i915_gem_execbuffer2)==64);
void *oi_media_alloc(size_t bytes, size_t alignment) {
    return memalign(alignment,bytes);
}

// R8-C01. Encode both directions through the same illumos sys/ioccom.h.
// The second value models the other header's macro, not a loaded kernel.
static_assert(sizeof(drm_i915_getparam_t)==16);
static_assert(offsetof(drm_i915_getparam_t,param)==0);
static_assert(offsetof(drm_i915_getparam_t,value)==8);
constexpr unsigned int from_gfx = DRM_IOCTL_I915_GETPARAM;
constexpr unsigned int as_iowr =
    DRM_IOWR((DRM_COMMAND_BASE + DRM_I915_GETPARAM), drm_i915_getparam_t);
template<unsigned int U, unsigned int R> void oi_getparam_layout() {}
template void oi_getparam_layout<from_gfx, as_iowr>();

// R8-C06. Use the reviewed Intel declaration and OpenIndiana base types.
static_assert(I915_GEM_CREATE_EXT_SET_PAT==2);
static_assert(sizeof(i915_user_extension)==32);
static_assert(sizeof(drm_i915_gem_create_ext)==24);
static_assert(offsetof(drm_i915_gem_create_ext,extensions)==16);
static_assert(sizeof(drm_i915_gem_create_ext_set_pat)==40);
static_assert(offsetof(drm_i915_gem_create_ext_set_pat,base)==0);
static_assert(offsetof(drm_i915_gem_create_ext_set_pat,pat_index)==32);
static_assert(offsetof(drm_i915_gem_create_ext_set_pat,rsvd)==36);
