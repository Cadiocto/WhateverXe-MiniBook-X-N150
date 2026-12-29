/* SPDX-License-Identifier: MIT
 * CPU-only observation of the call to Mesa's no-op i915 shim. Never
 * interprets, executes or writes through GPU virtual addresses. */
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <string.h>
#include "util/os_file.h"
#define C3_SHIM_LIMIT 512
/* Single-client CPU fixture. Hold an independent reference to the original
 * opening through END. Check both the shim map and OS file descriptions:
 * the shim does not interpose dup2, which can leave the map stale. */
static int n150_begin_fd = -1;
static int n150_witness_fd = -1;
__attribute__((visibility("default"))) int n150_shim_same_open(int fd, int begin);
__attribute__((visibility("default"))) int n150_shim_open_finish(void);
int
n150_shim_open_finish(void)
{
   int witness = n150_witness_fd;
   n150_witness_fd = -1;
   /* Keep n150_begin_fd as a spent marker even after an unsuccessful END. */
   return witness >= 0 && close(witness) == 0;
}

int
n150_shim_same_open(int fd, int begin)
{
   if (fd < 0 || (begin != 0 && begin != 1))
      return 0;
   struct shim_fd *current = drm_shim_fd_lookup(fd);
   if (!current)
      return 0;
   if (begin) {
      if (n150_begin_fd >= 0)
         return 0;
      n150_begin_fd = fd;
      n150_witness_fd = fcntl(fd, F_DUPFD_CLOEXEC, 3);
      if (n150_witness_fd < 0)
         return 0;
   }
   int same = n150_witness_fd >= 0 && current == drm_shim_fd_lookup(n150_witness_fd) &&
      current == drm_shim_fd_lookup(n150_begin_fd) &&
      os_same_file_description(n150_witness_fd, n150_begin_fd) == 0 &&
      os_same_file_description(n150_witness_fd, fd) == 0;
   if (begin && !same)
      n150_shim_open_finish();
   return same;
}
static unsigned n150_exec_count;
static uint32_t n150_sizes[C3_SHIM_LIMIT];
static struct drm_i915_gem_execbuffer2 n150_args;
static struct drm_i915_gem_exec_object2 n150_bos[C3_SHIM_LIMIT];
static struct drm_i915_gem_exec_fence n150_fence;
static int
n150_shim_exec(int fd, unsigned long req, void *arg)
{
   if (!n150_shim_same_open(fd, 0)) {
      n150_shim_open_finish();
      abort();
   }
   fprintf(stderr, "TL13_OPEN EXEC same=1\n");
   const struct drm_i915_gem_execbuffer2 *a = arg;
   fprintf(stderr, "CPU shim EXECBUFFER2 #%u flags=%#llx context=%llu objects=%u bytes=%u fences=%u\n",
           ++n150_exec_count, (unsigned long long)a->flags,
           (unsigned long long)a->rsvd1, a->buffer_count, a->batch_len, a->num_cliprects);
   if (n150_exec_count != 1 || req != DRM_IOCTL_I915_GEM_EXECBUFFER2 ||
       !a->buffer_count || a->buffer_count > C3_SHIM_LIMIT || a->num_cliprects != 1 ||
       !a->buffers_ptr || !a->cliprects_ptr)
      return -EINVAL;
   n150_args = *a;
   n150_args.buffers_ptr = n150_args.cliprects_ptr = 0;
   memcpy(n150_bos, (void *)(uintptr_t)a->buffers_ptr, sizeof(*n150_bos) * a->buffer_count);
   memcpy(&n150_fence, (void *)(uintptr_t)a->cliprects_ptr, sizeof(n150_fence));
   struct shim_fd *sf = drm_shim_fd_lookup(fd);
   if (!sf)
      return -EINVAL;
   /* Private no-op Mesa only. Retain read-only synthetic state in
    * temporary container storage. Never export process pointers or the
    * contents of the SSBO, fine-fence or workaround pages. */
   const char *path = getenv("N150_SHIM_STATE");
   FILE *state = path && !getenv("N150_SHIM_FAIL") ? fopen(path, "wbx") : NULL;
   if (path && !getenv("N150_SHIM_FAIL") && !state)
      abort();
   size_t total = 0;
   for (unsigned i = 0; i < a->buffer_count; ++i) {
      struct shim_bo *bo = drm_shim_bo_lookup(sf, n150_bos[i].handle);
      if (!bo)
         return -EINVAL;
      n150_sizes[i] = bo->size;
      /* Read only the active bytes of the synthetic batch from the shim
       * while its reference is held. Never follow GPU virtual addresses. */
      if (!i && !getenv("N150_SHIM_FAIL")) {
         uint8_t bytes[4096];
         if (a->batch_start_offset || !a->batch_len || a->batch_len > sizeof(bytes) ||
             a->batch_len > bo->size ||
             pread(shim_device.mem_fd, bytes, a->batch_len, bo->mem_addr) !=
             (ssize_t)a->batch_len)
            abort();
         for (uint32_t j = 0; j < a->batch_len; j++) {
            if (!(j % 64))
               fprintf(stderr, "TL13_BATCH %u ", j);
            fprintf(stderr, "%02x", (unsigned)bytes[j]);
            if (j % 64 == 63 || j + 1 == a->batch_len)
               fputc('\n', stderr);
         }
      }
      if (state && i && !(n150_bos[i].flags & EXEC_OBJECT_WRITE)) {
         uint8_t data[4096];
         if (!bo->size || bo->size % sizeof(data) ||
             bo->size > 8 * 1024 * 1024 - total)
            abort();
         total += bo->size;
         for (size_t j = 0; j < bo->size; j += sizeof(data)) {
            if (pread(shim_device.mem_fd, data, sizeof(data), bo->mem_addr + j) !=
                (ssize_t)sizeof(data) || fwrite(data, sizeof(data), 1, state) != 1)
               abort();
         }
      }
      drm_shim_bo_put(bo);
   }
   if (state && fclose(state))
      abort();
   if (getenv("N150_SHIM_FAIL")) {
      errno = EINTR;
      return -1;
   }
   return 0;
}
__attribute__((visibility("default"))) unsigned
n150_shim_snapshot(unsigned ctx, unsigned handle, unsigned signal, FILE *save);
unsigned
n150_shim_snapshot(unsigned ctx, unsigned handle, unsigned signal, FILE *save)
{
   if (!save)
      return n150_exec_count;
   if (n150_exec_count != 1 || ctx != n150_args.rsvd1 ||
       !handle || !signal || signal != n150_fence.handle)
      abort();
   if (fwrite(&handle, sizeof(handle), 1, save) != 1 ||
       fwrite(&n150_args, sizeof(n150_args), 1, save) != 1 ||
       fwrite(&n150_fence, sizeof(n150_fence), 1, save) != 1 ||
       fwrite(n150_bos, sizeof(*n150_bos), n150_args.buffer_count, save) != n150_args.buffer_count ||
       fwrite(n150_sizes, sizeof(*n150_sizes), n150_args.buffer_count, save) != n150_args.buffer_count)
      abort();
   return n150_exec_count;
}
