"""Private copies of Mesa 26.2.7 and media-driver 24.4.4. No device I/O."""
import hashlib

IRIS = 'src/gallium/drivers/iris/iris_fence.c'
MEDIA = 'media_softlet/linux/common/os/i915/mos_bufmgr.c'


def apply(path, expected, edits, log, edit):
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    if before != expected:
        raise ValueError('unreviewed synchronization source '+str(path))
    edit(path, edits, log)
    return dict(before=before, after=hashlib.sha256(path.read_bytes()).hexdigest())


def iris(root, log, edit):
    # A dummy signaled object is only valid if NO dependency required export.
    # Each successful import transfers an owned handle; fd remains borrowed.
    edits = [
        ('''   intel_ioctl(fd, DRM_IOCTL_SYNCOBJ_CREATE, &args);

   return args.handle;''',
         '''   return intel_ioctl(fd, DRM_IOCTL_SYNCOBJ_CREATE, &args) ? 0 : args.handle;'''),
        ('''   intel_ioctl(sync_fd, SYNC_IOC_MERGE, &args);
   close(new_fd);
   close(sync_fd);

   return args.fence;''',
         '''   const int ret = intel_ioctl(sync_fd, SYNC_IOC_MERGE, &args);
   close(new_fd);
   close(sync_fd);

   return ret ? -1 : args.fence;'''),
        ('''      intel_ioctl(screen->fd, DRM_IOCTL_SYNCOBJ_HANDLE_TO_FD, &args);
      fd = sync_merge_fd(fd, args.fd);''',
         '''      if (intel_ioctl(screen->fd, DRM_IOCTL_SYNCOBJ_HANDLE_TO_FD, &args) ||
          args.fd < 0) {
         if (fd >= 0)
            close(fd);
         return -1;
      }
      fd = sync_merge_fd(fd, args.fd);
      if (fd < 0)
         return -1;'''),
        ('''      intel_ioctl(screen->fd, DRM_IOCTL_SYNCOBJ_HANDLE_TO_FD, &args);
      gem_syncobj_destroy(screen->fd, args.handle);
      return args.fd;''',
         '''      if (!args.handle)
         return -1;
      const int ret = intel_ioctl(screen->fd, DRM_IOCTL_SYNCOBJ_HANDLE_TO_FD, &args);
      gem_syncobj_destroy(screen->fd, args.handle);
      return ret ? -1 : args.fd;'''),
        ('''   if (intel_ioctl(screen->fd, DRM_IOCTL_SYNCOBJ_FD_TO_HANDLE, &args) == -1) {''',
         '''   if (type == PIPE_FD_TYPE_NATIVE_SYNC && !args.handle) {
      *out = NULL;
      return;
   }

   if (intel_ioctl(screen->fd, DRM_IOCTL_SYNCOBJ_FD_TO_HANDLE, &args)) {''')]
    for name, first in [('syncobj','*out = NULL;'), ('fine','free(syncobj);'), ('fence','free(fine);')]:
        start = '   if (!'+name+') {\n'
        edits.append((start+'      '+first,
                      start+'      gem_syncobj_destroy(screen->fd, args.handle);\n      '+first))
    return apply(root/IRIS, '3b7acbbb0149c8be2beabafac030ad79b35633216e19bbbf162df00c46c8945a',
                 edits, log, edit)


PAYLOAD = '''// EXECBUFFER2_WR takes a borrowed input fd in bits 31:0 and returns
// a new fd in bits 63:32. Validate before taking the submission lock.
static bool
mos_exec_fence_payload(uint64_t flags, const int *fence, uint64_t *payload)
{
    const uint64_t input = flags & (I915_EXEC_FENCE_SUBMIT | I915_EXEC_FENCE_IN);
    const bool output = (flags & I915_EXEC_FENCE_OUT) != 0;
    if (input == (I915_EXEC_FENCE_SUBMIT | I915_EXEC_FENCE_IN) ||
        ((input || output) && !fence) || (input && *fence < 0))
        return false;
    *payload = output ? (0xffffffffULL << 32) : 0;
    if (input)
        *payload |= static_cast<uint32_t>(*fence);
    return true;
}

'''


def media(root, log, edit, *, after_cap9=False):
    edits = [('drm_export int\ndo_exec2(', PAYLOAD+'drm_export int\ndo_exec2(')]
    for n in (2, 3):
        anchor = ('     unsigned int flags, int *fence\n     )\n{\n\n    struct mos_bufmgr_gem *bufmgr_gem'
                  if n == 2 else '    uint64_t flags = _flags;\n    uint64_t num_bo = _num_bo;')
        cut = anchor.rindex('\n')
        edits.append((anchor, anchor[:cut]+'''
    uint64_t fence_payload;
    if (!mos_exec_fence_payload(flags, fence, &fence_payload))
        return -EINVAL;
'''+anchor[cut:]))
        old = '''    execbuf.rsvd2 = 0;
    if(''' + ('flags & I915_EXEC_FENCE_SUBMIT' if n == 2 else
                  '(flags & I915_EXEC_FENCE_SUBMIT) || (flags & I915_EXEC_FENCE_IN)') + ''')
    {
        execbuf.rsvd2 = *fence;
    }
    ''' + ('' if n == 2 else 'else ') + '''if(flags & I915_EXEC_FENCE_OUT)
    {
        execbuf.rsvd2 = -1;
    }'''
        edits.append((old,'    execbuf.rsvd2 = fence_payload;'))
        prefix = ('        mos_update_buffer_offsets2(bufmgr_gem, ctx, bo);\n    }' if n == 2 else
                  '    bufmgr_gem->exec2_objects = exec_info.pSavePreviousExec2Objects;')
        edits.append((prefix+'\n\n    if(flags & I915_EXEC_FENCE_OUT)',
                      prefix+'\n\n    if (ret == 0 && (flags & I915_EXEC_FENCE_OUT))'))
    expected = ('65f24e0ad83e6f2a1c17abbc986b287b5cc7b727953b430eeed40cf41d0cc397'
                if after_cap9 else
                'a59fb9533b4113f3dd19ab9a144fcaeb2b01dfb9aa95a4eafcac5a39d2e5bb3a')
    return apply(root/MEDIA, expected, edits, log, edit)


BO = 'src/gallium/drivers/iris/iris_bufmgr.c'
I915 = 'src/gallium/drivers/iris/i915/iris_bufmgr.c'


def private_bo(root, log, edit):
    # A transport, handle or memory error says nothing about GPU idleness.
    # Preserve the dependency list and allow a later successful query.
    edits = [
        ('   return iris_bo_wait_syncobj(bo, 0) == -ETIME;',
         '   return iris_bo_wait_syncobj(bo, 0) != 0;'),
        ('   const int handles_len = bo->deps_size * IRIS_BATCH_COUNT * 2 + is_external;',
         '''   if (bo->deps_size > (INT32_MAX - 1) / (IRIS_BATCH_COUNT * 2)) {
      simple_mtx_unlock(&bufmgr->bo_deps_lock);
      return -EOVERFLOW;
   }
   const int handles_len = bo->deps_size * IRIS_BATCH_COUNT * 2 + is_external;'''),
        ('''   int handle_count = 0;

   if (is_external) {''',
         '''   if (handles_len && !handles) {
      simple_mtx_unlock(&bufmgr->bo_deps_lock);
      return -ENOMEM;
   }
   int handle_count = 0;

   if (is_external) {'''),
        ('''      if (external_implicit_syncobj)
         handles[handle_count++] = external_implicit_syncobj->handle;''',
         '''      if (!external_implicit_syncobj) {
         ret = -EIO;
         goto out;
      }
      handles[handle_count++] = external_implicit_syncobj->handle;'''),
        ('   struct iris_syncobj *iris_syncobj = iris_create_syncobj(bufmgr);',
         '''   struct iris_syncobj *iris_syncobj = iris_create_syncobj(bufmgr);
   if (!iris_syncobj)
      return NULL;'''),
        ('''      fprintf(stderr, "DRM_IOCTL_SYNCOBJ_FD_TO_HANDLE ioctl failed (%d)\\n",
              errno);''',
         '''      fprintf(stderr, "DRM_IOCTL_SYNCOBJ_FD_TO_HANDLE ioctl failed (%d)\\n",
              errno);
      close(sync_file_fd);
      goto error_export;''')]
    return apply(root/BO, 'f63dc0b4cf1e43e49be0aa00be856be6001f226c273cbb25317aaed9a0de5a6e',
                 edits, log, edit)


def external_bo(root, log, edit):
    anchor = '   if (intel_ioctl(iris_bufmgr_get_fd(bufmgr), DRM_IOCTL_I915_GEM_BUSY, &busy))'
    return apply(root/I915, 'ef21264d95a5ef2f693918a508c4a6047bf5a4158d68839919b06163c70de0b6',
                 [(anchor+'\n      return false;', anchor+'\n      return true;')], log, edit)
