/* SPDX-License-Identifier: MIT
 * Diagnostic reader on a previously bound console transport.
 * This API reports the outcome and never authorizes or submits work.
 */
#ifndef N150_CLIENT_H
#define N150_CLIENT_H
#include "../../tl11/first/check3_abi.h"
#include "receive.h"
struct first_id;
extern int first_npe_receive(const struct first_id *, n150_reader *, void *,
    struct n150_receipt *);
#endif
