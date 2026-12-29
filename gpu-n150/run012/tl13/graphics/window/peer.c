// SPDX-License-Identifier: MIT
/* Little endian Linux only. One window, two pixmaps, no network listener. */
#include "peer.h"
#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>
#include <xcb/present.h>

enum { W = 1200, H = 1920, ROWS = 40 };
static uint32_t image[W * H];
static pthread_t thread;
static int pair[2];

static void send_bytes(int fd, const void *buf, size_t n)
{
    const uint8_t *p = buf;
    while (n) {
        ssize_t got = write(fd, p, n);
        assert(got > 0);
        n -= (size_t)got;
        p += got;
    }
}

static void notify(int fd, uint16_t seq, unsigned type, unsigned selector,
    const xcb_present_pixmap_request_t *r)
{
    uint8_t buf[40] = {35,128};
    memcpy(buf+2,&seq,2);
    buf[8] = type;
    buf[12] = selector;
    buf[16] = 21;
    memcpy(buf+20,&r->serial,4);
    if (type == XCB_PRESENT_COMPLETE_NOTIFY) {
        buf[4] = 2;
        buf[24] = buf[32] = 1;
        send_bytes(fd,buf,40);
    } else {
        memcpy(buf+24,&r->pixmap,4);
        send_bytes(fd,buf,32);
    }
}

static void *peer(void *arg)
{
    int fd = *(int *)arg;
    uint8_t buf[262144];
    assert(recv(fd, buf, 12, MSG_WAITALL) == 12 && buf[0] == 'l');
    const uint8_t setup[40] = {
        [0]=1,[2]=11,[6]=8,[15]=1,[16]=255,[17]=255,
        [26]=255,[27]=255,[32]=32,[33]=32,[34]=8,[35]=255
    };
    send_bytes(fd,setup,40);
    uint32_t width = W, row = 0, presented = 0, readbacks = 0;
    for (uint16_t seq = 1;; ++seq) {
        ssize_t got = recv(fd,buf,4,MSG_WAITALL);
        if (!got) break;
        assert(got == 4);
        size_t len = 4U*(buf[2] + 256U*buf[3]);
        assert(len >= 4 && len <= sizeof(buf));
        if (len > 4)
            assert(recv(fd,buf+4,len-4,MSG_WAITALL) == (ssize_t)len-4);
        uint8_t reply[32] = {1};
        memcpy(reply+2,&seq,2);
        if (buf[0] == XCB_QUERY_EXTENSION) {
            assert(len == 16 && !memcmp(buf+8,"Present",7));
            reply[8] = 1;
            reply[9] = 128;
        } else if (buf[0] == XCB_PUT_IMAGE) {
            xcb_put_image_request_t r;
            memcpy(&r, buf, sizeof(r));
            assert(len == sizeof(r) + W*ROWS*4 && r.width == W && r.height == ROWS &&
                !r.dst_x && r.dst_y >= 0 && (uint32_t)r.dst_y == row && r.depth == 24 && row+ROWS <= H &&
                r.drawable == 22+presented%2 && r.gc == 18 && r.format == XCB_IMAGE_FORMAT_Z_PIXMAP);
            memcpy(image+row*W,buf+sizeof(r),W*ROWS*4);
            row += ROWS;
            continue;
        } else if (buf[0] == XCB_CONFIGURE_WINDOW) {
            assert(len == 16 && buf[4] == 21 && buf[8] == XCB_CONFIG_WINDOW_WIDTH);
            memcpy(&width,buf+12,4);
            continue;
        } else if (buf[0] == XCB_GET_GEOMETRY) {
            assert(len == 8 && buf[4] == 21);
            reply[1] = 24;
            memcpy(reply+16,&width,2);
            reply[18] = H & 255;
            reply[19] = H >> 8;
        } else if (buf[0] == 128) {
            xcb_present_pixmap_request_t r;
            assert(len == sizeof(r) && buf[1] == XCB_PRESENT_PIXMAP);
            memcpy(&r,buf,sizeof(r));
            assert(r.window == 21 && width == W && row == H && r.pixmap == 22+presented%2 &&
                r.serial == (presented < 4 ? presented/2 + 1 : presented-1));
            if (presented%2) notify(fd,seq,1,10,&r);
            notify(fd,seq,2,11,&r);
            notify(fd,seq,2,12,&r);
            if (!(presented%2)) notify(fd,seq,1,10,&r);
            ++presented;
            continue;
        } else if (buf[0] == XCB_GET_IMAGE) {
            assert(buf[4] == 21 && row == H && presented == ++readbacks);
            uint32_t words = W*H;
            memcpy(reply+4,&words,4);
            reply[1] = 24;
            send_bytes(fd,reply,sizeof(reply));
            send_bytes(fd,image,sizeof(image));
            row = 0;
            continue;
        } else {
            assert(buf[0] == XCB_GET_INPUT_FOCUS && len == 4);
        }
        send_bytes(fd,reply,sizeof(reply));
    }
    assert(readbacks == 16 && presented == 16 && !row);
    assert(!close(fd));
    return NULL;
}

xcb_connection_t *peer_start(void)
{
    assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
    assert(!pthread_create(&thread,NULL,peer,&pair[1]));
    xcb_connection_t *c = xcb_connect_to_fd(pair[0],NULL);
    assert(c && !xcb_connection_has_error(c));
    return c;
}

void peer_end(xcb_connection_t *c)
{
    xcb_disconnect(c);
    assert(!pthread_join(thread,NULL));
}
