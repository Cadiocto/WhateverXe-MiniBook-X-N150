/* Compile only into the isolated, synthetic transport fixture. */
#if !defined(CHECK3_FIXTURE) || !defined(CHECK3_CAPTURE)
#error No synthetic GPU results in the qualification build
#endif
#include "capture.h"

static void
capture_data(void)
{
    uint32_t words[FIRST_SIZE];
    for (unsigned i = 0; i < FIRST_SIZE; ++i)
        words[i] = seed_word(&id, i);
    words[FIRST_TARGET] ^= UINT32_C(0x9e3779b9);
    if (IS("word"))
        words[FIRST_SIZE-1] ^= 1;
    const uint32_t *observed = first_capture_readback(&id, words);
    assert(observed && observed != words);
    assert(!memcmp(observed, words, sizeof words));
    words[0] ^= 1;
    assert(observed[0] != words[0]);
    if (IS("recopy"))
        (void)first_capture_readback(&id, words);
}

static void
capture_outcome(const struct first_binding *b, const struct first_submission *j,
    const struct first_engine *e, const struct first_stop *stop, int error)
{
    struct first_result r = {
        .id=id, .binding=*b, .job=*j, .witness=*e,
        .ns=4321, .primary=FIRST_COMPUTE_ONLY, .sent=true, .timely=true,
        .exact=true, .executor=true, .stopped=!error, .cleanup=error
    };
    if (!error)
        r.stop = *stop;
    if (IS("deadline")) r.ns = FIRST_NS;
    if (IS("wrong-job")) ++r.job.fence;
    if (IS("foreign")) ++r.id.word[2];
    if (IS("control")) r.control = true;
    if (IS("wrong-stop")) ++r.stop.idle_generation;
    first_capture_finish(&r);
    if (IS("finish-twice"))
        first_capture_finish(&r);
}

static void
save_fixture(void)
{
    int d = open(".", O_RDONLY | O_DIRECTORY);
    assert(d >= 0);
    int status = first_capture_save(d);
    if (IS("occupied"))
        assert(status == EEXIST);
    else if (IS("public"))
        assert(status == EPERM);
    else if (IS("nominal") || IS("early") || IS("copyout") ||
        IS("busy") || IS("drain"))
        assert(!status);
    else
        assert(status == EPROTO);
    assert(first_capture_save(d) == EPERM);
    assert(!close(d));
}
