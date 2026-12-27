/* Included only in the TL10 host fixture. The test parent owns the
 * fallback image. The disposable child's private loader state cannot
 * change it. Only writes to the simulated trial disk are made durable.
 * No disk, BE, EFI service, GPU, network or trial OS participates. */
#undef environ
#include <unistd.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <signal.h>
#include <poll.h>
#define environ loader_environ

#include <ctype.h>
#include <endian.h>

/* The selection of a physical label and the handling of an import error
 * are from the pinned vdev_read_bootenv. Only VB_NVLIST is modelled.
 * The codec below intentionally accepts only our two one-byte values. */
#define VB_RAW 0
#define NV_UNIQUE_NAME 1
#define nvlist_create(flags) (abort(), (nvlist_t *)NULL)
#define nvlist_add_uint64(...) abort()
#define nvlist_add_string(...) abort()

static unsigned invalid_payload;
static unsigned label_reads;

static int vdev_label_read(vdev_t *vd, int l, vdev_boot_envblock_t *be,
                           size_t offset, size_t size)
{
    assert(vd == &leaf && l >= 0 && l < VDEV_LABELS);
    assert(offset == offsetof(vdev_label_t, vl_be) && size == sizeof *be);
    label_reads |= 1u << l;
    if (bad_reads & (1u << l)) return EIO;
    memset(be, 0, sizeof *be);
    be->vbe_version = htobe64(VB_NVLIST);
    be->vbe_bootenv[0] = invalid_payload & (1u << l) ? 2 : labels[l].once;
    return 0;
}

static nvlist_t *nvlist_import(const char *data, size_t size)
{
    assert(size == sizeof cached.vbe_bootenv);
    if (data[0] == 2) return NULL;
    assert(data[0] == 0 || data[0] == 1);
    cached.once = data[0];
    return &cached;
}

static int stop_at = -1;
static int ready_fd;
static nvlist_t *trial_disk;

static void checkpoint(int stage)
{
    if (stop_at != stage) return;
    /* The pipe reports only the point of injection to the test harness.
     * No status or recovery service in the trial environment is used. */
    char marker = (char)stage;
    assert(write(ready_fd, &marker, 1) == 1);
    alarm(20); /* bound the wait even if the test parent exits */
    for (;;) pause();
}

static bool known_default(void)
{
    /* Independent observer of the fixture, never a cached Loader read.
     * A normal selection or a missing key in a single copy is insufficient. */
    if (no_pool || bad_reads || invalid_payload) return false;
    for (unsigned l=0; l<VDEV_LABELS; ++l)
        if (labels[l].once) return false;
    return true;
}

/* TL11 MAIN */
/* Included in the offline harness after the verified c893 loader routines.
 * Exercise every combination of label states, failed reads on the first
 * and second boot, and lost writes. No real device, pool or EFI services. */
{
    unsigned full = (1u << VDEV_LABELS) - 1;
    unsigned schedules = 0, repeated = 0, delayed = 0, clean = 0;
    assert(VDEV_LABELS == 4);
    for (unsigned armed = 0; armed <= full; ++armed)
    for (unsigned first = 0; first <= full; ++first)
    for (unsigned lost = 0; lost <= full; ++lost)
    for (unsigned second = 0; second <= full; ++second) {
        setup(false);
        for (unsigned i = 0; i < VDEV_LABELS; ++i)
            labels[i].once = (armed >> i) & 1;
        bad_reads = first;
        bad_writes = lost;
        /* The first readable label wins. A cold stop after selection
         * never runs any recovery hook in the kernel or login session. */
        unsigned readable = full & ~first;
        bool trial1 = (armed & (readable & -readable)) != 0;
        startup(trial1 ? TRIAL : DEFAULT);
        assert(writes == (trial1 ? VDEV_LABELS : 0));
        unsigned left = trial1 ? armed & lost : armed;
        for (unsigned i = 0; i < VDEV_LABELS; ++i)
            assert(labels[i].once == ((left >> i) & 1));

        /* Even a manual selection of the original BE cannot erase a
         * conflicting persistent key on an unreadable label. */
        if (!trial1 && armed == 0) {
            assert(!setenv("currdev", TRIAL, 1));
            expect_device(TRIAL);
            assert(!strcmp(env_getenv("loaddev")->ev_value, DEFAULT));
        } else {
            assert(!setenv("currdev", DEFAULT, 1));
            expect_device(DEFAULT);
        }
        cold();
        bad_writes = 0;
        bad_reads = second;
        readable = full & ~second;
        bool trial2 = (left & (readable & -readable)) != 0;
        startup(trial2 ? TRIAL : DEFAULT);
        if (!armed) {
            assert(!trial2 && !writes);
            clean++;
        }
        repeated += trial1 && trial2;
        delayed += !trial1 && trial2;
        schedules++;
    }
    assert(schedules == 65536 && clean == 4096 && repeated == 9920 && delayed == 10880);
    printf("c893 RAM: %u schedules, %u repeat, %u delayed, %u clean volatile returns\n",
           schedules, repeated, delayed, clean);
    cold();
}

/* Process loss at each durable-write boundary, before consuming the
 * key, after EFI selection and before the loader has even probed.
 * The only external stop is of a child created here by fork(). */
{
    unsigned full = (1u << VDEV_LABELS) - 1;
    unsigned cuts = 0, stale = 0, fallback = 0;
    trial_disk = mmap(NULL, sizeof labels, PROT_READ | PROT_WRITE,
                      MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    assert(trial_disk != MAP_FAILED);
    for (int fault=0; fault<3; ++fault)
    for (int stage=0; stage<=6; ++stage) {
        int fds[2], status;
        char marker = -1;
        setup(false);
        assert(known_default());
        for (unsigned i=0; i<VDEV_LABELS; ++i)
            trial_disk[i].once = true;
        assert(!pipe(fds));
        assert(!fflush(NULL));
        pid_t child = fork();
        assert(child >= 0);
        if (!child) {
            assert(!close(fds[0]));
            ready_fd = fds[1];
            stop_at = stage;
            memcpy(labels, trial_disk, sizeof labels);
            remove_failed = fault == 1;
            lost_write = fault == 2;
            checkpoint(6);
            startup(TRIAL);
            assert(!strcmp(env_getenv("zfs-bootonce")->ev_value, TRIAL));
            checkpoint(5);
            _exit(88);
        }
        assert(!close(fds[1]));
        struct pollfd watch = { .fd=fds[0], .events=POLLIN };
        int ready = poll(&watch, 1, 5000);
        if (ready == 1 && (watch.revents & POLLIN))
            assert(read(fds[0], &marker, 1) == 1);
        assert(!kill(child, SIGKILL));
        assert(waitpid(child, &status, 0) == child);
        assert(ready == 1 && marker == stage && WIFSIGNALED(status) &&
               WTERMSIG(status) == SIGKILL);
        assert(!close(fds[0]));
        cuts++;

        unsigned left = 0;
        for (unsigned i=0; i<VDEV_LABELS; ++i)
            if (trial_disk[i].once) left |= 1u << i;
        unsigned written = stage == 6 ? 0u : (unsigned)MIN(stage, VDEV_LABELS);
        assert(left == (fault ? full : (full << written) & full));
        stale += left != 0;

        /* Two separate fallback probes. The trial image is not attached.
         * Verify the unchanged default before, during and after each. */
        for (unsigned boot=0; boot<2; ++boot) {
            assert(!environ && !pool.spa_bootenv && known_default());
            startup(DEFAULT);
            assert(!env_getenv("zfs-bootonce") && known_default() && !writes);
            assert(!strcmp(env_getenv("loaddev")->ev_value, DEFAULT));
            cold();
            fallback++;
        }

        /* Negative control on a scratch copy. Never reconnect a real
         * ambiguous medium to discover how often it selects the trial. */
        memcpy(labels, trial_disk, sizeof labels);
        assert(known_default() == !left);
        bad_reads = left ? (left & -left) - 1 : 0;
        startup(left ? TRIAL : DEFAULT);
        assert(writes == (left ? VDEV_LABELS : 0));
        cold();
    }
    assert(!munmap(trial_disk, sizeof labels));
    trial_disk = NULL;
    assert(cuts == 21 && stale == 19 && fallback == 42);
    printf("c893 RAM: %u interrupted probes, %u stale keys, %u isolated selections, 0 fallback writes\n",
           cuts, stale, fallback);
}

/* A stale key can reappear even after two normal selections. One or
 * two boots alone do not prove that the local fallback is independent. */
{
    unsigned delayed = 0;
    for (unsigned k=0; k<VDEV_LABELS; ++k) {
        setup(false);
        labels[k].once = true;
        bad_reads = 1u << k;
        for (unsigned i=0; i<2; ++i) {
            startup(DEFAULT);
            assert(!known_default() && !writes && !env_getenv("zfs-bootonce"));
        }
        bad_reads = (1u << k) - 1;
        startup(TRIAL);
        assert(writes == VDEV_LABELS && env_getenv("zfs-bootonce"));
        delayed++;
    }
    setup(false);
    bad_reads = 1u << 3;
    startup(DEFAULT);
    assert(!known_default() && !writes);
    cold();
    bad_reads = 0;
    no_pool = true;
    assert(!probe_zfs_currdev(1) && !known_default() && !writes);
    cold();
    printf("c893 RAM: %u delayed choices after two normal selections, 2 unknown states rejected\n",
           delayed);
}

{
    setup(true);
    invalid_payload = 1;
    label_reads = 0;
    startup(DEFAULT);
    assert(label_reads == 1 && !writes && !known_default());
    assert(!env_getenv("zfs-bootonce") && labels[1].once);
    bad_reads = 1;
    label_reads = 0;
    startup(TRIAL);
    assert(label_reads == 3 && writes == VDEV_LABELS && env_getenv("zfs-bootonce"));
    assert(!known_default());
    cold();
    puts("c893 RAM: invalid first payload hides later bootonce until next read, no fallback on import failure");
}
