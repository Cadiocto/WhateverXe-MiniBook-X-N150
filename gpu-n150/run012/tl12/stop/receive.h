/* SPDX-License-Identifier: MIT
 * Client transport for a single already authenticated owner endpoint.
 * Only TAKE can be retried on EAGAIN. Never repeat the original END.
 */
#ifndef N150_RECEIVE_H
#define N150_RECEIVE_H
#include <errno.h>
#include <string.h>
#ifndef N150_CHECK3_ABI_H
#include "../../tl11/first/check3_abi.h"
#endif
#include "receipt.h"

typedef int n150_reader(void *, struct n150_receipt *);

static inline int
n150_receive(const struct n150_check3_frame *last, n150_reader *read_once,
    void *endpoint, struct n150_receipt *out)
{
    if (!out)
        return EINVAL;
    if (!last || !read_once || !endpoint) {
        *out = (struct n150_receipt){0};
        return EINVAL;
    }
    struct n150_receipt io = { .frame = *last };
    *out = (struct n150_receipt){0};
    int error = read_once(endpoint, &io);
    if (error)
        return error > 0 ? error : EIO;
    const struct n150_c3_stop zero = {0};
    if (last->op < N150_C3_BEGIN || last->op >= N150_C3_END ||
        last->version != N150_C3_VERSION || last->bytes != sizeof(*last) ||
        last->grant.flags != N150_C3_GRANT_OK || !last->grant.generation ||
        memcmp(&last->stop, &zero, sizeof(zero)) ||
        memcmp(&io.frame, last, __builtin_offsetof(struct n150_check3_frame, stop)) ||
        (unsigned)io.primary > 4095 || (unsigned)io.first_cleanup > 4095 ||
        (unsigned)io.stop_error > 4095 || (unsigned)io.release_error > 4095 ||
        io.stop_error == EBUSY || io.release_error == EBUSY ||
        ((io.stop_error || io.release_error) ?
            memcmp(&io.frame.stop, &zero, sizeof(zero)) != 0 :
            !n150_stop_valid(&io.frame, last->grant.generation)))
        return EPROTO;
    *out = io;
    return 0; /* Receipt only. No assertion about execution. */
}
#endif
