
/* The first 38 callback tests inject the outer transport. These cases
 * exercise the actual OPEN, snapshot, FINISH and TAKE on the same stage.
 * A cancelled BEGIN has no engine execution or fence. */
void verify_owner_reply(void *stage, const void *console, int release, int closed)
{
    struct owner_channel q = {stage, console, 112233};
    struct n150_receipt r;
    int err = n150_receive(&accepted, read_terminal, &q, &r);
    if (closed) {
        assert(err == EPERM && !r.frame.stop.flags);
    } else {
        assert(!err && r.frame.op == N150_C3_BEGIN && !r.frame.job.fence);
        assert(!r.primary && r.first_cleanup == EBUSY && !r.stop_error);
        assert(r.release_error == release);
        if (release)
            assert(!r.frame.stop.flags);
        else
            assert(n150_stop_valid(&r.frame, epoch));
    }
    assert(n150_receive(&accepted, read_terminal, &q, &r) == EPERM);
    assert(halts == 1 && revokes == 1 && !ctx.refs);
}
