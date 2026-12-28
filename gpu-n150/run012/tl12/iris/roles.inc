   /* Second pass of the CPU fixture. No handles, addresses or payloads in the log. */
   {
      struct pipe_resource *res = batch->fine_fences.ref.res;
      if (!res || !batch->last_fence || batch->last_fence->ref.res != res ||
          batch->fine_fences.ref.offset != batch->last_fence->ref.offset ||
          batch->fine_fences.map != batch->last_fence->map ||
          !batch->last_fence->syncobj || !batch->ice->check3.signal ||
          batch->last_fence->syncobj->handle != batch->ice->check3.signal)
         abort();
      struct iris_bo *fbo = iris_get_backing_bo(iris_resource_bo(res));
      unsigned int found = 0;
      for (unsigned j = 0; j < validation_count; ++j) {
         const struct drm_i915_gem_exec_object2 *o = &validation_list[j];
         bool target = o->handle == batch->ice->check3.gem;
         bool fine = o->handle == fbo->gem_handle;
         bool wa = o->handle == screen->workaround_bo->gem_handle;
         bool write = (o->flags & EXEC_OBJECT_WRITE) != 0;
         if (write != (target || fine || wa) || (target && fine) ||
             (wa && (target || fine || screen->workaround_bo->size != 4096 ||
                     screen->workaround_address.bo != screen->workaround_bo ||
                     screen->workaround_address.offset > 4088)) ||
             (fine && (fbo->size != 4096 || batch->fine_fences.ref.offset > 4092)))
            abort();
         if (write) {
            if (wa) fprintf(stderr, "TL13_WA index=%u offset=%u\n", j,
                            (unsigned)screen->workaround_address.offset);
            if (fine) fprintf(stderr, "TL13_FINE index=%u offset=%u\n", j, (unsigned)batch->fine_fences.ref.offset);
            fprintf(stderr, "CPU writer index=%u role=%s\n", j,
                    target ? "target" : wa ? "workaround" : "fine-fence");
            found++;
         }
      }
      if (found != 3)
         abort();
   }
