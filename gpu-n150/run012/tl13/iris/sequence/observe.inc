   /* Upstream Iris, single-threaded CPU-only shim. Compare the live
    * context pointer because the shim returns a constant context ID. */
   {
      static const struct iris_context *first;
      if (!first)
         first = batch->ice;
      if (!first || first != batch->ice)
         abort();
      unsigned wa = 0, writable = 0;
      for (unsigned j = 0; j < validation_count; j++) {
         const struct drm_i915_gem_exec_object2 *o = &validation_list[j];
         if (o->handle == screen->workaround_bo->gem_handle) {
            if (screen->workaround_bo->size != 4096)
               abort();
            wa++;
            writable += (o->flags & EXEC_OBJECT_WRITE) != 0;
         }
      }
      fprintf(stderr, "TL13_PAIR IRIS kind=%s ice=1 ctx=%u bos=%u wa=%u write=%u\n",
              batch->name == IRIS_BATCH_RENDER ? "render" :
              batch->name == IRIS_BATCH_COMPUTE ? "compute" : "copy",
              (unsigned)batch->i915.ctx_id, validation_count, wa, writable);
   }
