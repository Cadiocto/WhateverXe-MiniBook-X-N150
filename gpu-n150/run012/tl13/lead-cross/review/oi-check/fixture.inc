/* SPDX-License-Identifier: MIT
 * Compiled only into a disposable fixture. No device or production copies.
 * Gather a model receipt from s.last, independently of capture.frames. */
#if !defined(CHECK3_FIXTURE) || !defined(CHECK3_CAPTURE)
#error CPU fixture only
#endif
    if (IS("nominal")) {
        assert(!s.live && s.spent && !s.primary && !s.cleanup && stops == 1);
        assert(s.last.op == N150_C3_RETIRED);
        assert(!n150_snapshot(&channel, 12, &s.last, s.primary, s.cleanup, 0));
        struct n150_receipt r = { .frame = s.last };
        r.frame.stop = (struct n150_c3_stop){0};
        assert(take(&channel, &r) == EAGAIN);
        assert(!n150_finish(&channel, 41, 12, 0));
        assert(!take(&channel, &r));
        assert(take(&channel, &r) == EPERM);
        int terminal = open("owner.bin", O_WRONLY | O_CREAT | O_EXCL, 0600);
        assert(terminal >= 0);
        assert(write(terminal, &r, sizeof r) == (ssize_t)sizeof r);
        assert(!close(terminal));
    }
