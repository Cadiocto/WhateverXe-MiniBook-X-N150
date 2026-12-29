// SPDX-License-Identifier: MIT
#ifndef N150_BLIT_REFERENCE_H
#define N150_BLIT_REFERENCE_H
#include "blit.h"

struct rgba { uint8_t r, g, b, a; };
void reference_seed(void);
void reference_apply(const struct n150_blit *op);
unsigned reference_errors(const struct rgba *actual, bool panel, bool top);
#endif
