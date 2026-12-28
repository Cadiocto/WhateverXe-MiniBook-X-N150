/* SPDX-License-Identifier: MIT
 * Read-only ABI probe. No DRM access, no recording of synthetic frames.
 */
#include <stddef.h>
#include <stdio.h>
#include "policy.h"
#include "receive.h"

#define FIELD(name, offset) _Static_assert(offsetof(struct n150_check3_frame, name) == offset, #name)
FIELD(ctx_id, 32);
FIELD(grant, 48);
FIELD(binding, 128);
FIELD(job, 160);
FIELD(engine, 184);
FIELD(stop, 200);
_Static_assert(sizeof(void *) == 8 && sizeof(long) == 8, "LP64");
_Static_assert(FIRST_SIZE == 3072 && FIRST_TARGET == 1535, "words");
_Static_assert(N150_C3_END == 5 && N150_C3_VERSION == 1, "version");
_Static_assert(offsetof(struct n150_receipt, primary) == 224 &&
    offsetof(struct n150_receipt, first_cleanup) == 228 &&
    offsetof(struct n150_receipt, stop_error) == 232 &&
    offsetof(struct n150_receipt, release_error) == 236, "receipt");

int main(void)
{
    const unsigned endian = 1;
    if (*(const unsigned char *)&endian != 1)
        return 1;
    printf("LP64 LE v%u ioctl=%08x frame=%zu count=%d bytes=%zu receipt=%zu words=%d target=%d\n",
        N150_C3_VERSION, (unsigned)DRM_IOCTL_I915_N150_CHECK3,
        sizeof(struct n150_check3_frame), N150_C3_END,
        N150_C3_END * sizeof(struct n150_check3_frame),
        sizeof(struct n150_receipt), FIRST_SIZE, FIRST_TARGET);
    return 0;
}
