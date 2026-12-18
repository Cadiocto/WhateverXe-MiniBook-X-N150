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
