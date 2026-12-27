/* SPDX-License-Identifier: MIT
 * Private, amd64, little-endian. No GL names, pointers, native bools,
 * credentials or device addresses cross this boundary. */
#ifndef N150_CHECK3_ABI_H
#define N150_CHECK3_ABI_H
#if defined(_KERNEL) || defined(__KERNEL__)
#include <linux/types.h>
#else
#include <stdint.h>
#include <sys/ioctl.h>
#endif

#define N150_C3_VERSION 1u
enum n150_c3_op {
    N150_C3_BEGIN = 1, N150_C3_BIND, N150_C3_JOB, N150_C3_RETIRED, N150_C3_END
};

/* For positive evidence every required bit must be present. Reject unknown
 * bits, reset and fault indications, and fields from later stages. */
enum n150_c3_bits {
    N150_C3_EXCLUSIVE = 1, N150_C3_PINNED = 2,
    N150_C3_AUTHORIZED = 4, N150_C3_SCANOUT = 8,
    N150_C3_IRIS = 16, N150_C3_HARDWARE = 32,
    N150_C3_SHADER = 64, N150_C3_WRITE = 128,
    N150_C3_RESET = 256, N150_C3_FAULT = 512,
    N150_C3_IDLE = 1024, N150_C3_DRAIN = 2048,
    N150_C3_REVOKED = 4096, N150_C3_CONSUMED = 8192
};
#define N150_C3_GRANT_OK (N150_C3_EXCLUSIVE | N150_C3_PINNED | \
    N150_C3_AUTHORIZED | N150_C3_SCANOUT)
#define N150_C3_EXEC_OK (N150_C3_IRIS | N150_C3_HARDWARE | \
    N150_C3_SHADER | N150_C3_WRITE)
#define N150_C3_STOP_OK (N150_C3_IDLE | N150_C3_DRAIN | \
    N150_C3_REVOKED | N150_C3_CONSUMED)

struct n150_c3_grant {
    uint64_t owner, generation, context, domain, console, device;
    uint32_t segment, bdf, vendor, product, subvendor, subproduct, revision, flags;
};
struct n150_c3_binding {
    uint64_t gem, arm;
    uint32_t bytes, offset, range, reserved;
};
struct n150_c3_job {
    uint64_t timeline, seqno, fence;
};
struct n150_c3_engine {
    uint32_t engine_class, instance, dispatches, flags;
};
struct n150_c3_stop {
    uint64_t idle_generation, drain_generation;
    uint32_t flags, reserved;
};
struct n150_check3_frame {
    uint32_t version, bytes, op, reserved;
    uint32_t id[4]; /* one-use correlation ID, never a capability */
    /* File-local context at BEGIN, GEM at BIND, syncobj at JOB. */
    uint32_t ctx_id, handle, syncobj, pad;
    /* All fields from here on must be zero on input. */
    struct n150_c3_grant grant;
    struct n150_c3_binding binding;
    struct n150_c3_job job;
    struct n150_c3_engine engine;
    struct n150_c3_stop stop;
};
_Static_assert(sizeof(struct n150_check3_frame) == 224, "CHECK3 wire size");
_Static_assert(__builtin_offsetof(struct n150_check3_frame, grant) == 48, "CHECK3 input");
_Static_assert(__builtin_offsetof(struct n150_check3_frame, stop) == 200, "CHECK3 stop");
#define DRM_IOCTL_I915_N150_CHECK3 _IOWR('d', 0x7f, struct n150_check3_frame)
_Static_assert((uint32_t)DRM_IOCTL_I915_N150_CHECK3 == 0xc0e0647fu, "CHECK3 ioctl");
#endif
