/* Host-only, no I/O beyond diagnostics. Actual c893 routines in .inc files.
 * nvlist codec, device parsing, storage, firmware and Forth are NOT emulated
 * in full. Model one ZFS leaf with four independently persistent labels. */
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <sys/queue.h>
#define setenv loader_setenv
#define environ loader_environ
#define __unused __attribute__((unused))
#include "headers.inc"

#define MIN(a,b) ((a)<(b)?(a):(b))
#define DEVT_ZFS 1
#define DATA_TYPE_STRING 1
#define VDEV_STATE_HEALTHY 1
#define DEFAULT "existing-default"
#define TEST_DATASET "separate-disposable"
#define TRIAL "zfs:" TEST_DATASET ":"
struct devsw { int dv_type; } zfs_dev = {DEVT_ZFS};
struct devdesc { struct devsw *d_dev; int d_unit; };
struct zfs_devdesc { struct devdesc dd; uint64_t pool_guid, root_guid; };
typedef struct { bool once; } nvlist_t;
typedef nvlist_t vdev_boot_envblock_t;
typedef struct { nvlist_t vl_be; } vdev_label_t;
typedef struct vdev {
    STAILQ_HEAD(, vdev) v_children;
    STAILQ_ENTRY(vdev) v_childlink;
    int v_state;
    void *v_phys_write;
    char *v_name;
} vdev_t;
typedef struct { vdev_t *spa_root_vdev; nvlist_t *spa_bootenv; } spa_t;
static vdev_t leaf, root;
static spa_t pool;
static nvlist_t labels[VDEV_LABELS], cached;
static unsigned bad_writes, bad_reads, writes;
static bool remove_failed, no_pool, lost_write, lib_error;

/* libzfs fixture. Only the key under test survives a simulated cold start.
 * No disk, ZFS library, nvlist serialization or EFI services involved. */
typedef enum {lzbe_add, lzbe_replace} lzbe_flags_t;
typedef int libzfs_handle_t, zpool_handle_t;
enum { VB_NVLIST = 1 };
static int handle;
static libzfs_handle_t *libzfs_init(void) { return &handle; }
static void libzfs_fini(int *h) { assert(h == &handle); }
static const char *libzfs_error_description(int *h)
{
    assert(h == &handle);
    return "injected save/cancel error";
}
static zpool_handle_t *zpool_open(int *h, const char *name)
{
    assert(h == &handle && !strcmp(name, "fixture"));
    return h;
}
static void zpool_close(int *h) { assert(h == &handle); }
static int zpool_get_bootenv(int *h, nvlist_t **n)
{
    assert(h == &handle);
    *n = malloc(sizeof (**n));
    assert(*n);
    **n = labels[0];
    return 0;
}
static int zpool_set_bootenv(int *h, nvlist_t *n)
{
    assert(h == &handle);
    if (lib_error) return EIO;
    for (unsigned l=0; l<VDEV_LABELS; ++l) labels[l] = *n;
    return 0;
}
#define fnvlist_free free
#define nvlist_free free
static nvlist_t *fnvlist_alloc(void) { return calloc(1,sizeof(nvlist_t)); }
static int nvlist_lookup_uint64(nvlist_t *n, const char *k, uint64_t *v)
{
    assert(n && !strcmp(k, BOOTENV_VERSION));
    *v = VB_NVLIST;
    return 0;
}
static void fnvlist_add_uint64(nvlist_t *n, const char *k, uint64_t v)
{
    assert(n && !strcmp(k, BOOTENV_VERSION) && v == VB_NVLIST);
}
static void fnvlist_add_string(nvlist_t *n, const char *k, const char *v)
{
    assert(!strcmp(k, OS_BOOTONCE) && !strcmp(v, TRIAL));
    n->once = true;
}
static int nvlist_exists(nvlist_t *n, const char *k)
{
    assert(!strcmp(k, OS_BOOTONCE));
    return n->once;
}
static void fnvlist_remove(nvlist_t *n, const char *k)
{
    assert(nvlist_exists(n,k));
    n->once = false;
}
static int nvlist_lookup_string(nvlist_t *n, const char *k, char **v)
{
    if (!nvlist_exists(n,k)) return ENOENT;
    *v = TRIAL;
    return 0;
}
static int vdev_write_bootenv_impl(vdev_t *, vdev_boot_envblock_t *);
static int vdev_label_write(vdev_t *vd, int l, nvlist_t *be, size_t offset)
{
    assert(vd == &leaf && offset == 0);
    writes++;
    if (bad_writes & (1u << l)) return EIO;
    if (!lost_write) labels[l] = *be;
    return 0;
}
static int vdev_write_bootenv(vdev_t *vd, nvlist_t *nv)
{
    return vdev_write_bootenv_impl(vd, nv);
}
static nvlist_t *vdev_read_bootenv(vdev_t *vd)
{
    assert(vd == &leaf);
    for (unsigned l=0; l<VDEV_LABELS; ++l)
        if (!(bad_reads & (1u << l))) {
            cached = labels[l];
            return &cached;
        }
    return NULL;
}
static spa_t *spa_find_by_dev(struct zfs_devdesc *d)
{
    return d->pool_guid == 1 && !no_pool ? &pool : NULL;
}
static int nvlist_find(nvlist_t *n, const char *key, int type, void *p,
                       char **v, int *len)
{
    assert(!p && type == DATA_TYPE_STRING && !strcmp(key, "illumos:bootonce"));
    if (!n->once) return ENOENT;
    *v = TRIAL;
    *len = strlen(TRIAL);
    return 0;
}
static int nvlist_remove(nvlist_t *n, const char *key, int type)
{
    assert(!strcmp(key, OS_BOOTONCE) && type == DATA_TYPE_STRING);
    if (remove_failed) return EIO;
    n->once = false;
    return 0;
}
static size_t test_strlcpy(char *d, const char *s, size_t size)
{
    assert(size > strlen(s));
    return (size_t)snprintf(d, size, "%s", s);
}
#define strlcpy test_strlcpy
static bool sanity_check_currdev(void) { return !no_pool; }
static int zfs_attach_nvstore(void *d) { assert(d); return 0; }
static char *efi_fmtdev(struct devdesc *d) { assert(d); return DEFAULT; }
static int efi_parsedev(struct devdesc **out, const char *str, void *end)
{
    assert(!end);
    if (strcmp(str, DEFAULT) && strcmp(str, TRIAL)) return EINVAL;
    *out = calloc(1,sizeof (**out));
    return *out ? 0 : ENOMEM;
}
#include "loader.inc"

static void cold(void)
{
    while (environ) {
        struct env_var *ev = environ;
        environ = ev->ev_next;
        free(ev->ev_value);
        free(ev->ev_name);
        free(ev);
    }
    pool.spa_bootenv = NULL;
}
static void setup(bool arm)
{
    cold();
    bad_writes = bad_reads = writes = 0;
    remove_failed = no_pool = lost_write = lib_error = false;
    for (unsigned l=0; l<VDEV_LABELS; l++) labels[l].once = false;
    if (arm) {
        char *name = NULL;
        assert(lzbe_set_boot_device("fixture", lzbe_add, TEST_DATASET) == 0);
        assert(lzbe_get_boot_device("fixture", &name) == 0);
        assert(name && !strcmp(name, TEST_DATASET));
        free(name);
    }
}
static void expect_device(const char *dev)
{
    assert(!strcmp(env_getenv("currdev")->ev_value, dev));
}
static void startup(const char *dev)
{
    cold();
    assert(probe_zfs_currdev(1));
    expect_device(dev);
}
int main(void)
{
    STAILQ_INIT(&root.v_children);
    STAILQ_INIT(&leaf.v_children);
    STAILQ_INSERT_TAIL(&root.v_children, &leaf, v_childlink);
    pool.spa_root_vdev = &root;
    leaf.v_state = VDEV_STATE_HEALTHY;
    leaf.v_phys_write = &leaf;
    setup(true);
    startup(TRIAL);
    assert(writes == VDEV_LABELS);
    startup(DEFAULT);
    puts("PERSISTENT success: only one trial");

    setup(true);
    assert(lzbe_set_boot_device("fixture", lzbe_add, "") == 0);
    char *name = NULL;
    assert(lzbe_get_boot_device("fixture", &name) == ENOENT && !name);
    startup(DEFAULT);
    puts("PERSISTENT cancel: stored key removed");

    setup(true);
    lib_error = true;
    assert(lzbe_set_boot_device("fixture", lzbe_add, "") == EIO);
    lib_error = false;
    startup(TRIAL);
    puts("PERSISTENT cancel error: pending choice remains");

    setup(true);
    lost_write = true;
    startup(TRIAL);
    lost_write = false;
    startup(TRIAL);
    puts("PERSISTENT lost acknowledged writes: repeat after power loss");

    setup(true);
    remove_failed = true;
    startup(TRIAL);
    remove_failed = false;
    startup(TRIAL);
    puts("PERSISTENT remove error: trial selected twice");

    setup(true);
    bad_reads = (1u<<VDEV_LABELS)-1;
    startup(DEFAULT);
    bad_reads = 0;
    startup(TRIAL);
    puts("PERSISTENT read error: unexpected delayed trial");

    for (unsigned l=0; l<VDEV_LABELS; ++l) {
        setup(true);
        bad_writes = 1u << l;
        startup(TRIAL);
        assert(writes == VDEV_LABELS && labels[l].once);
        bad_writes = 0;
        bad_reads = (1u << l)-1;
        startup(TRIAL);
        startup(DEFAULT);
    }
    puts("PERSISTENT partial writes: all 4 stale labels select trial on fresh read");

    /* Power loss: state before, between and after durable label writes.
     * Each subsequent boot reads the earliest label still readable. */
    for (unsigned cut=0; cut<=VDEV_LABELS; ++cut) {
        setup(true);
        for (unsigned i=0; i<cut; ++i) labels[i].once = false;
        if (cut < VDEV_LABELS) bad_reads = (1u << cut)-1;
        startup(cut < VDEV_LABELS ? TRIAL : DEFAULT);
        startup(DEFAULT);
    }
    puts("PERSISTENT power cut: only final durable image excludes stale reads");

    setup(false);
    startup(DEFAULT);
    assert(setenv("currdev", "unknown", 1) == EINVAL);
    expect_device(DEFAULT);
    assert(!setenv("currdev", TRIAL, 1));
    expect_device(TRIAL);
    assert(!strcmp(env_getenv("loaddev")->ev_value, DEFAULT));
    /* Explicit cancel while still in the loader. */
    assert(!setenv("currdev", DEFAULT, 1));
    expect_device(DEFAULT);
    startup(DEFAULT);
    assert(!writes);
    puts("RAM only: invalid selection refused, cancel, restart, no label writes");

    setup(false);
    no_pool = true;
    assert(!probe_zfs_currdev(1));
    no_pool = false;
    startup(DEFAULT);
    assert(!writes);
    puts("RAM only: pre-selection failure, restart with pool available");

    for (unsigned cut=0; cut<=3; ++cut) {
        setup(false);
        startup(DEFAULT);
        if (cut >= 1) assert(!setenv("currdev", TRIAL, 1));
        if (cut >= 2) expect_device(TRIAL);
        /* No callback from the trial OS, including a hang after handoff. */
        if (cut >= 3) cold();
        startup(DEFAULT);
        startup(DEFAULT);
        assert(!writes);
    }
    cold();
    puts("RAM only: cold reset discards selection before and after assumed handoff");
    puts("HOST ONLY. No firmware, controller flush, loader config, reset or BE qualified.");
}
