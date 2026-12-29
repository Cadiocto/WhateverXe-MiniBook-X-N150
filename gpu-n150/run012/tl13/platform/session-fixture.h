/* SPDX-License-Identifier: MIT */
typedef int file_t;
typedef struct { const void *cookie; int (*read)(void); } source_t;
typedef struct {
    void *driver;
    int (*observe)(void);
    struct { source_t engine, fabric; } display;
} npe_panel_t;
static file_t original, other;
static int client, child;
#ifdef TEST_session
static const void *curproc;
static _Atomic int gets, releases;
static file_t *getf(int fd)
{
    if (fd < 3 || fd > 5) return NULL;
    gets++;
    return fd==5 ? &other : &original;
}
static void releasef(int fd)
{
    assert(fd>=3 && fd<=5 && ++releases <= gets);
}
#endif
