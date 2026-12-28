/* SPDX-License-Identifier: MIT
 * Host-only. Include the real CHECK-3 function with the Mesa definitions
 * of its private object graph. No GL dispatch, ioctls, real fds or memory
 * registration. Synthetic inputs do not attest execution.
 */
#include "iris_fence.c"
#include "first.h"
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>

/* Never let an unexpected success from the provider reach a host fd. */
int __wrap_fstat(int, struct stat *);
int __wrap_fcntl(int, int, ...);
int __wrap_ioctl(int, unsigned long, ...);
int __wrap_fstat(int fd, struct stat *s) { abort(); }
int __wrap_fcntl(int fd, int cmd, ...) { abort(); }
int __wrap_ioctl(int fd, unsigned long op, ...) { abort(); }

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "fixture line %d\n", __LINE__); abort(); } } while (0)
static struct gl_context ctx, *current;
static struct iris_context ice;
static struct iris_screen screen;
static struct gl_sync_object sync_obj;
static int refs;
static simple_mtx_t dep;
static unsigned char manager_id;
struct gl_context *_mesa_get_current_context(void) { return current; }
int iris_bufmgr_get_fd(struct iris_bufmgr *b)
{
    CHECK(b == (void *)&manager_id);
    return 523;
}
simple_mtx_t *iris_bufmgr_get_bo_deps_lock(struct iris_bufmgr *b)
{
    CHECK(b == (void *)&manager_id);
    return &dep;
}
struct gl_sync_object *_mesa_get_and_ref_sync(struct gl_context *c, GLsync token, bool retain)
{
    CHECK(c == &ctx && retain && refs == 0);
    if ((void *)token != &sync_obj) return NULL;
    refs++;
    return &sync_obj;
}
void _mesa_unref_sync_object(struct gl_context *c, struct gl_sync_object *s, int n)
{
    CHECK(c == &ctx && s == &sync_obj && n == 1 && refs == 1);
    refs--;
}
/* The observer compares the flush function address. Any attempt to
 * actually flush or interact with the platform fails this test. */
BITSET_WORD intel_debug[BITSET_WORDS(INTEL_DEBUG_MAX)];
void iris_flush_dirty_dmabufs(struct iris_context *c) { abort(); }
void _iris_batch_flush(struct iris_batch *b, const char *f, int n) { abort(); }
void intel_ds_device_process(struct intel_ds_device *d, bool eof) { abort(); }
void iris_measure_frame_end(struct iris_context *c) { abort(); }
void iris_fine_fence_destroy(struct iris_screen *s, struct iris_fine_fence *f) { abort(); }
struct iris_fine_fence *iris_fine_fence_new(struct iris_batch *b) { abort(); }

int main(void)
{
    static struct gl_shared_state shared;
    static struct gl_context foreign;
    static struct pipe_context foreign_pipe;
    static struct pipe_screen foreign_screen;
    static struct gl_buffer_object foreign_buffer;
    static struct gl_pipeline_object shader;
    static struct gl_shader_program program;
    static struct gl_program cs;
    static struct gl_buffer_object object;
    static struct iris_resource resource;
    static struct iris_bo bo;
    static struct intel_device_info dev;
    static struct pipe_fence_handle fence;
    static struct iris_fine_fence fine;
    static struct iris_syncobj actual, same_number;
    static struct iris_bo_screen_deps deps;
    static struct first_ticket ticket;
    struct first_id id = {{31, 33, 37, 39}};
    int fd;
    uint32_t context, handle, signal;
    unsigned refused = 0;
    struct iris_batch *batch = &ice.batches[IRIS_BATCH_COMPUTE];
#define OBSERVE(p,n,s) n150_iris_check3_v1((p),(n),(s),&fd,&context,&handle,&signal)
#define OPEN() OBSERVE(0,0,NULL)
#define BIND() OBSERVE(19,56,NULL)
#define JOB() OBSERVE(19,56,&sync_obj)
#define REJECT(call,field,value) do { __typeof__(field + 0) saved = (field); \
    (field) = (value); CHECK((call) != 0 && !refs); (field) = saved; ++refused; } while (0)
    CHECK(first_npe_begin(&id, &ticket) == EINVAL && !ticket.abort_required);
    CHECK(first_npe_begin(&id, &ticket) == EBUSY && !ticket.abort_required);
    CHECK(OPEN() == EINVAL);
    current = &ctx;
    ctx.pipe = &ice.ctx;
    ctx.Shared = &shared;
    shared.RefCount = 1;
    ice.ctx.flush = iris_fence_flush;
    ice.ctx.screen = (struct pipe_screen *)&screen;
    screen.bufmgr = (struct iris_bufmgr *)&manager_id;
    screen.fd = 523;
    screen.devinfo = &dev;
    dev.kmd_type = INTEL_KMD_TYPE_I915;
    dev.pci_device_id = 0x46d4;
    dev.pci_dev = 2;
    batch->i915.ctx_id = 88;
    REJECT(OPEN(), shared.RefCount, 2);
    REJECT(OPEN(), ctx.GLThread.enabled, true);
    REJECT(OPEN(), dev.pci_device_id, 0x46d3);
    REJECT(OPEN(), dev.pci_bus, 1);
    REJECT(OPEN(), dev.pci_revision_id, 1);
    REJECT(OPEN(), dev.no_hw, true);
    REJECT(OPEN(), batch->noop_enabled, true);
    REJECT(OPEN(), screen.fd, 524);
    REJECT(OPEN(), batch->i915.ctx_id, 0);
    CHECK(!OPEN() && fd==523 && context==88 && !handle && !signal);
    CHECK(OPEN() == EBUSY);
    ctx._Shader = &shader;
    shader.CurrentProgram[MESA_SHADER_COMPUTE] = &cs;
    cs.Id = 19;
    ctx.Shader.ActiveProgram = &program;
    program.Name = 19;
    ctx.ShaderStorageBuffer = &object;
    struct gl_buffer_binding *slot=&ctx.ShaderStorageBufferBindings[0];
    slot->BufferObject = &object;
    slot->Offset = slot->Size = 4096;
    object.Ctx = &ctx;
    object.Name = 56;
    object.Size = 12288;
    object.buffer = (struct pipe_resource *)&resource;
    object.buffer->screen = ice.ctx.screen;
    object.buffer->target = PIPE_BUFFER;
    object.buffer->width0 = 12288;
    resource.bo = &bo;
    bo.gem_handle = 97;
    bo.size = 12288;
    bo.bufmgr = screen.bufmgr;
    REJECT(BIND(), cs.Id, 1);
    REJECT(BIND(), object.Ctx, &foreign);
    REJECT(BIND(), ctx.ShaderStorageBuffer, &foreign_buffer);
    REJECT(BIND(), object.buffer->screen, &foreign_screen);
    REJECT(BIND(), program.Name, 33);
    REJECT(BIND(), object.Name, 33);
    REJECT(BIND(), object.DeletePending, true);
    REJECT(BIND(), object.Size, 16384);
    REJECT(BIND(), slot->Offset, 0);
    REJECT(BIND(), slot->Size, 8192);
    REJECT(BIND(), bo.real.imported, true);
    REJECT(BIND(), bo.real.reusable, true);
    REJECT(BIND(), bo.gem_handle, 0);
    CHECK(!BIND() && handle==97 && !signal);
    CHECK(BIND() == EBUSY);
    CHECK(JOB() == EINVAL);
    simple_mtx_init(&dep,mtx_plain);
    simple_mtx_init(&sync_obj.mutex,mtx_plain);
    sync_obj.SyncCondition = GL_SYNC_GPU_COMMANDS_COMPLETE;
    sync_obj.fence = &fence;
    ice.check3.submitted = true;
    ice.check3.signal = actual.handle = same_number.handle = 718;
    fence.fine[IRIS_BATCH_COMPUTE] = &fine;
    batch->last_fence = &fine;
    fine.syncobj = &actual;
    bo.deps = &deps;
    bo.deps_size = 1;
    deps.write_syncobjs[IRIS_BATCH_COMPUTE] = &actual;
    REJECT(JOB(), bo.gem_handle, 98);
    REJECT(JOB(), sync_obj.Flags, 1);
    REJECT(JOB(), fence.unflushed_ctx, &foreign_pipe);
    REJECT(JOB(), actual.handle, 719);
    REJECT(JOB(), bo.deps_size, 0);
    deps.write_syncobjs[IRIS_BATCH_COMPUTE] = &same_number;
    CHECK(JOB() == EIO && !refs && !signal);
    deps.write_syncobjs[IRIS_BATCH_COMPUTE] = &actual;
    CHECK(!JOB() && !refs && fd==523 && context==88 && handle==97 && signal==718);
    simple_mtx_destroy(&dep);
    simple_mtx_destroy(&sync_obj.mutex);
    printf("Mesa observer CPU: %u field mismatches, same-number different object, duplicate OPEN/BIND, ref balance. No GPU.\n", refused);
}
