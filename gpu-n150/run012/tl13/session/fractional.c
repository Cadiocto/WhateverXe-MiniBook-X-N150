// SPDX-License-Identifier: MIT
/* Real CPU decode and frame reordering. Reuse the synthetic VA reference
 * tracker and the VPP recorder, without opening a device or X connection. */
#define main original_avsync
#include "avsync.c"
#undef main

static int64_t at;
static int sample(void *arg, int64_t *us)
{
    assert(arg == &at);
    *us = at;
    return 0;
}

static void evaluate(const char *codec, const char *path, int64_t clock_us,
                     unsigned expected)
{
    struct n150_screen screen = {.audio_clock=sample, .audio=&at};
    struct decoder s = {.device=av_buffer_alloc(1), .playback=1, .va=&s,
                        .consume=n150_video_screen, .opaque=&screen};
    at = clock_us;
    fixture = &s;
    sent = syncs = 0;
    for (unsigned i=0; i<12; ++i) {
        refs[i] = av_buffer_alloc(1);
        assert(refs[i]);
#ifdef PRIOR
        pts[i] = (100100LL*i + 1)/3;  /* nearest */
#else
        pts[i] = (100100LL*i + 2)/3;  /* first eligible microsecond */
#endif
    }
    assert(s.device && !decode(&s,-1,path,codec,0));
    assert(!s.queued && !s.device && !s.ctx && !s.fmt && s.vpp.phase==VPP_CLOSED);
    assert(syncs==12 && sent==12-expected && screen.dropped==expected);
    assert(!screen.next_pts && !s.preroll && order[sent-1]==11);
#ifdef N150_VIDEO_TRACE
    /* Every nonempty discard run starts at PTS zero and uses a fixed
     * audio sample. Later discarded frames must not lower the peak.
     * This sink never calls pace() or present_copy(). */
    assert(!screen.max_late_us);
#ifdef BEFORE_PEAK
    assert(!screen.trace.max_drop_late_us);
#else
    assert(screen.trace.max_drop_late_us==(expected ? clock_us : 0));
#endif
    if (clock_us==1000000)
        printf("%s pre-VPP: %u drops, peak %lld us, pre-X %lld us\n", codec,
               expected,(long long)screen.trace.max_drop_late_us,(long long)screen.max_late_us);
#endif
    for (unsigned i=0; i<sent; ++i)
        assert(order[i]==expected+i);
    for (unsigned i=0; i<12; ++i) {
        assert(av_buffer_get_ref_count(refs[i])==1);
        av_buffer_unref(&refs[i]);
    }
    fixture = NULL;
}

int main(int argc, char **argv)
{
    assert(argc==3);
    /* At each boundary exercise the last microsecond before it, and
     * the first on or after it. Validation includes the final frame. */
    unsigned early=0;
    for (unsigned i=1; i<12; ++i) {
        int64_t due=(100100LL*i+2)/3;
        unsigned dropped=i-1;
#ifdef PRIOR
        if (i%3==2) {
            dropped++;
            early++;
        }
#endif
        evaluate(argv[1],argv[2],due-1,dropped);
        evaluate(argv[1],argv[2],due,i);
    }
    evaluate(argv[1],argv[2],1000000,11);
    printf("%s 23 CPU decodes with simulated VA and audio, early drops %u, EOF kept\n",
           argv[1],early);
    return 0;
}
