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
    assert(schedules == 65536 && clean == 4096 && repeated && delayed);
    printf("c893 RAM: %u schedules, %u repeat, %u delayed, %u clean volatile returns\n",
           schedules, repeated, delayed, clean);
    cold();
}
