/* SPDX-License-Identifier: MIT
 * Synthetic transport only. No driver, ioctl or device access. */
#if !defined(CHECK3_FIXTURE) || !defined(CHECK3_CAPTURE)
#error CPU fixture only
#endif
static uint32_t owner_buffer[FIRST_SIZE];

static void save_owner(const char *name, const void *buf, size_t length)
{
    int out = open(name, O_CREAT | O_EXCL | O_WRONLY, 0600);
    assert(out >= 0);
    assert(write(out, buf, length) == (ssize_t)length);
    assert(!close(out));
}

static void record_dispatch(unsigned op)
{
    assert(IS("nominal"));
    if (op == N150_C3_JOB) {
        assert(s.live && !s.failed && s.last.op == N150_C3_JOB);
        save_owner("owner/job.bin", &s.last, sizeof s.last);
    }
    if (op == N150_C3_END) {
        assert(!s.live && s.spent && !s.primary && !s.cleanup && stops == 1);
        assert(s.last.op == N150_C3_RETIRED && n150_stop_valid(&s.last, 12));
        /* Second read while the fixture buffer still exists. Do not copy
         * from the client capture. Snapshot the model owner before release. */
        save_owner("owner/final.bin", owner_buffer, sizeof owner_buffer);
        assert(!n150_snapshot(&channel, 12, &s.last, s.primary, s.cleanup, 0));
        assert(!n150_finish(&channel, 41, 12, 0));
        /* No additional TAKE on the synchronous path. Observe the model
         * channel once in its single-threaded, quiescent READY state. */
        assert(n150_phase(&channel) == N150_READY);
        save_owner("owner/receipt.bin", &channel.reply, sizeof channel.reply);
    }
}
