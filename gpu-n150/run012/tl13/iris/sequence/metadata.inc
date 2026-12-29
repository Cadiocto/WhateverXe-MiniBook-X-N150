/* CPU no-op callback. No rendering, BO reads or wait completions. */
static unsigned pair_count;
static int
n150_shim_exec(int fd, unsigned long req, void *arg)
{
   const struct drm_i915_gem_execbuffer2 *a = arg;
   if (!a || req != DRM_IOCTL_I915_GEM_EXECBUFFER2 || !a->buffer_count ||
       a->buffer_count > C3_SHIM_LIMIT || !a->buffers_ptr || !a->rsvd1 ||
       a->num_cliprects > C3_SHIM_LIMIT || !a->batch_len ||
       !n150_shim_same_open(fd, pair_count == 0) || pair_count >= 32)
      abort();
   fprintf(stderr, "TL13_PAIR SHIM index=%u open=1 ctx=%llu bos=%u fences=%u\n",
           ++pair_count, (unsigned long long)a->rsvd1,
           a->buffer_count, a->num_cliprects);
   return 0;
}
