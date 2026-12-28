/* SPDX-License-Identifier: MIT
 * Optional userspace qualification diagnostics. No kernel ABI change. */
#ifndef N150_CAPTURE_H
#define N150_CAPTURE_H
#if !defined(CHECK3_QUALIFICATION) || !defined(CHECK3_CAPTURE) || defined(CHECK3_SOFTWARE)
#error Dedicated CHECK-3 qualification client required
#endif
#include "first.h"

/* Internal to the linked client. These functions never own a GL mapping. */
__attribute__((visibility("hidden"))) const uint32_t *
first_capture_readback(const struct first_id *, const uint32_t *);
__attribute__((visibility("hidden"))) void
first_capture_finish(const struct first_result *);

/* After first_check, once on the same thread. Accept a private directory fd.
 * Returns a positive errno on collection failure, never an execution status. */
int first_capture_save(int);
#endif
