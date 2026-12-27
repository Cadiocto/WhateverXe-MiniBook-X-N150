/* SPDX-License-Identifier: MIT */
#include "first.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>

int main(void)
{
    struct first_result result;
    assert(first_check(&result) == FIRST_OWNER);
#ifdef CHECK3_LINK_IRIS
    assert(result.provider_error == EINVAL);
#else
    assert(result.provider_error == ENOTSUP || result.provider_error == EINVAL);
#endif
    assert(!result.sent && !result.executor && !result.stopped && !result.cleanup);
    assert(first_check(&result) == FIRST_SPENT);
    puts("No current private Iris context, BEGIN refused before ioctl.");
    return 0;
}
