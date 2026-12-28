/* SPDX-License-Identifier: MIT
 * Diagnostic reader on a dedicated, pre-bound local stream. The environment
 * supplies the authenticated endpoint before BEGIN. No discovery, pathname,
 * identity claim, or driver control over this protocol. A status other than
 * EAGAIN is terminal. A failed transfer can never be retried as a TAKE.
 * One consumer and no concurrent fd mutation, as in providers.c.
 */
#ifndef CHECK3_RECEIPT_CHANNEL_H
#define CHECK3_RECEIPT_CHANNEL_H
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include "receive.h"

struct c3_endpoint {
    int fd;
    pid_t pid;
    dev_t dev;
    ino_t ino;
    int64_t deadline;
};
struct c3_reply {
    int32_t status;
    uint32_t reserved;
    struct n150_receipt result;
};
_Static_assert(sizeof(struct c3_reply)==248, "reply wire size");

static int64_t c3_millis(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) || t.tv_sec < 0 ||
        t.tv_sec > (INT64_MAX - 1000)/1000)
        return -1;
    return (int64_t)t.tv_sec*1000 + t.tv_nsec/1000000;
}
static int c3_attach(struct c3_endpoint *e, int source, int timeout_ms)
{
    struct stat s;
    int kind;
    socklen_t len = sizeof kind;
    int64_t now = c3_millis();
    if (!e || e->fd != -1 || source < 0 || timeout_ms < 1 ||
        timeout_ms > 30000 || now < 0 || now > INT64_MAX-timeout_ms)
        return EINVAL;
    int n = fcntl(source, F_DUPFD_CLOEXEC, 3);
    if (n < 0)
        return errno;
    if (fstat(n,&s) || !S_ISSOCK(s.st_mode) ||
        getsockopt(n,SOL_SOCKET,SO_TYPE,&kind,&len) ||
        len != sizeof kind || kind != SOCK_STREAM) {
        close(n);
        return EINVAL;
    }
    *e = (struct c3_endpoint){ n, getpid(), s.st_dev, s.st_ino, now+timeout_ms };
    return 0;
}
static int c3_io(struct c3_endpoint *e, void *p, size_t bytes, int output, int eof)
{
    unsigned char *data = p;
    while (bytes) {
        int64_t now = c3_millis();
        if (now < 0 || now >= e->deadline)
            return ETIMEDOUT;
        struct pollfd f = { e->fd, output ? POLLOUT : POLLIN, 0 };
        int ready = poll(&f, 1, (int)(e->deadline-now));
        if (ready < 0 && errno == EINTR)
            continue;
        if (ready <= 0)
            return ready == 0 ? ETIMEDOUT : EIO;
        now = c3_millis();
        if (now < 0 || now >= e->deadline)
            return ETIMEDOUT;
        ssize_t n = output ?
            send(e->fd,data,bytes,MSG_NOSIGNAL|MSG_DONTWAIT) :
            recv(e->fd,data,bytes,MSG_DONTWAIT);
        if (n < 0 && (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK))
            continue;
        if (n < 0)
            return EIO;
        if (eof)
            return n == 0 ? 0 : EPROTO;
        if (!n)
            return EPROTO;
        data += n;
        bytes -= (size_t)n;
    }
    return 0;
}
static int c3_read_once(void *arg, struct n150_receipt *io)
{
    struct c3_endpoint *e = arg;
    struct stat s;
    struct c3_reply r = {0};
    const struct n150_receipt zero = {0};
    unsigned char extra;
    if (!e || !io || e->fd < 0 || e->pid != getpid() ||
        fstat(e->fd,&s) || !S_ISSOCK(s.st_mode) ||
        s.st_dev != e->dev || s.st_ino != e->ino)
        return EPERM;
    int rc = c3_io(e,io,sizeof *io,1,0);
    if (!rc)
        rc = c3_io(e,&r,sizeof r,0,0);
    if (!rc && (r.reserved || (uint32_t)r.status > 4095 ||
        (r.status && memcmp(&r.result,&zero,sizeof zero))))
        rc = EPROTO;
    if (!rc && r.status == EAGAIN)
        return EAGAIN;
    if (!rc)
        rc = c3_io(e,&extra,1,0,1);
    int descriptor = e->fd;
    e->fd = -1;
    if (close(descriptor) && !rc)
        rc = EIO;
    if (rc)
        return rc;
    if (!r.status)
        *io = r.result;
    return r.status;
}
#endif
