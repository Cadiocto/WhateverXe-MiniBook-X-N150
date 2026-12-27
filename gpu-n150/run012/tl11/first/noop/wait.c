/* SPDX-License-Identifier: MIT
 * Only model Mesa's zero-time WAIT_FOR_SUBMIT feature query.
 * No pending fence is ever retired by this fixture. */
static int
n150_shim_wait(int fd, unsigned long req, void *arg)
{
   const struct drm_syncobj_wait *a = arg;
   if (a->flags == DRM_SYNCOBJ_WAIT_FLAGS_WAIT_FOR_SUBMIT &&
       a->count_handles == 1 && a->timeout_nsec == 0) {
      if (getenv("N150_SHIM_DEFER")) {
         fprintf(stderr, "CPU shim advertises deferred flush\n");
         errno = ETIME;
         return -1;
      }
      errno = EINVAL;
      return -1;
   }
   errno = ETIME;
   return -1;
}
