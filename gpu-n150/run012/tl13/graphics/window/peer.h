/* SPDX-License-Identifier: MIT */
#include <xcb/xcb.h>
xcb_connection_t *peer_start(void);
void peer_end(xcb_connection_t *);
