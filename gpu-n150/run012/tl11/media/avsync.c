// SPDX-License-Identifier: MIT
/* Real AVFrame/AVBufferRef ownership. Synthetic VA pool IDs and audio clock.
 * Exercise the same metadata, decode synchronization and VPP dispatch as play. */
#include <assert.h>
#include <libavcodec/avcodec.h>

static int receive_cpu(AVCodecContext *,AVFrame *);
#define avcodec_receive_frame receive_cpu
#include "decode.c"
#undef avcodec_receive_frame

enum { N=36 };
static const int64_t base=INT64_C(36000000000);
static AVBufferRef *refs[N];
static int64_t pts[N],position;
static unsigned syncs,sent,order[N];
static int sync_error,output_error,clock_error;
static struct decoder *fixture;

/* Interpose only in this test, after real FFmpeg reordering. No VA device
 * is opened. An opaque buffer tracks each surface until release. */
static int receive_cpu(AVCodecContext *ctx,AVFrame *f)
{
    int rc=avcodec_receive_frame(ctx,f);
    if (rc<0)
        return rc;
    unsigned i=syncs;
    assert(fixture && i<N && f->format==AV_PIX_FMT_YUV420P && !f->opaque_ref);
    f->opaque_ref=av_buffer_ref(refs[i]);
    f->hw_frames_ctx=av_buffer_allocz(sizeof(AVHWFramesContext));
    assert(f->opaque_ref && f->hw_frames_ctx);
    AVHWFramesContext *pool=(void *)f->hw_frames_ctx->data;
    pool->device_ref=fixture->device;
    pool->format=f->format=AV_PIX_FMT_VAAPI;
    pool->sw_format=AV_PIX_FMT_NV12;
    f->data[3]=(void *)(uintptr_t)i;
    position=i<4 ? pts[3] : pts[i-1];
    return 0;
}

VAStatus vaTerminate(VADisplay d)
{
    assert(fixture && d==fixture);
    return VA_STATUS_SUCCESS;
}

/* The test stops at VPP entry. This callback identifies the screen sink. */
int n150_video_screen(void *opaque,const VADRMPRIMESurfaceDescriptor *p,int64_t stamp)
{
    (void)opaque;
    (void)p;
    (void)stamp;
    abort();
}

static int sample_audio(void *opaque,int64_t *us)
{
    assert(opaque==&position);
    *us=position;
    return clock_error;
}

VAStatus vaSyncSurface2(VADisplay d,VASurfaceID id,uint64_t timeout)
{
    assert(d && id==syncs && timeout==2000000000ULL);
    syncs++;
    return sync_error ? VA_STATUS_ERROR_OPERATION_FAILED : VA_STATUS_SUCCESS;
}

int n150_video_process(VADisplay d,const struct n150_source *src,int64_t stamp,
                       n150_video_output *consumer,void *opaque)
{
    unsigned i=src->surface;
    assert(d && consumer==n150_video_screen && opaque && i<syncs && sent<N);
    assert(stamp==pts[i] && av_buffer_get_ref_count(refs[i])==2);
    assert(src->width==320 && src->height==192 && src->left==(fixture ? 0 : 2*(i%2)));
    order[sent++]=i;
    return output_error;
}

static int push(struct decoder *s,unsigned i)
{
    AVFrame *f=av_frame_alloc();
    assert(f && i<N);
    f->buf[0]=av_buffer_ref(refs[i]);
    f->hw_frames_ctx=av_buffer_allocz(sizeof(AVHWFramesContext));
    assert(f->buf[0] && f->hw_frames_ctx);
    AVHWFramesContext *pool=(void *)f->hw_frames_ctx->data;
    pool->device_ref=s->device;
    pool->format=f->format=AV_PIX_FMT_VAAPI;
    pool->sw_format=AV_PIX_FMT_NV12;
    f->data[3]=(void *)(uintptr_t)i;
    f->crop_left=2*(i%2);
    f->width=320+f->crop_left;
    f->height=192;
    f->best_effort_timestamp=pts[i];
    int rc=picture(s,f);
    av_frame_free(&f);
    return rc;
}

enum scenario { CATCHUP, VFR, LATE_EOF, SINGLE, NO_AUDIO, BACKWARDS,
                READ_ERROR, SYNC_ERROR, VPP_ERROR, LAST_ERROR, BAD_PTS };

static void check(enum scenario test)
{
    AVStream stream={.time_base={1,1000000}};
    AVStream *streams[]={&stream};
    AVFormatContext fmt={.streams=streams};
    AVCodecContext ctx={.profile=formats[0].profile};
    struct n150_screen screen={.audio_clock=sample_audio,.audio=&position};
    struct decoder s={.type=&formats[0],.ctx=&ctx,.fmt=&fmt,.va=&ctx,
        .device=av_buffer_alloc(1),.playback=1,.consume=n150_video_screen,.opaque=&screen};
    assert(s.device);
    syncs=sent=sync_error=output_error=clock_error=0;
    for (unsigned i=0;i<N;i++) {
        refs[i]=av_buffer_alloc(1);
        assert(refs[i]);
        pts[i]=base+40000*i;
    }
    if (test==NO_AUDIO)
        screen.audio_clock=NULL;
    if (test==VFR)
        for (unsigned i=1;i<N;i++)
            pts[i]+=4000000;
    assert(!prepare_queue(&s));
    assert((s.queued!=NULL)==(test!=NO_AUDIO) && ctx.extra_hw_frames==(test!=NO_AUDIO));
    unsigned count=test==SINGLE ? 1 : N;
    int rc=0;
    for (unsigned i=0;i<count && !rc;i++) {
        position=i ? pts[i-1] : base;
        if (test==CATCHUP || test==NO_AUDIO)
            position=i<4 ? pts[3] : pts[i-1];
        if (test==VFR && i==1)
            position=pts[1]-1;
        if (test==LATE_EOF || test==SINGLE)
            position=pts[N-1]+1000000;
        if (test==BACKWARDS && i==2)
            position=base-1;
        if (test==BAD_PTS && i==1)
            pts[i]=pts[0];
        sync_error=test==SYNC_ERROR && i==1;
        clock_error=test==READ_ERROR && i==1;
        output_error=test==VPP_ERROR && i==1;
        rc=push(&s,i);
        if (!rc && i)
            assert(av_buffer_get_ref_count(refs[i-1])==1);
    }
    if (!rc) {
        output_error=test==LAST_ERROR;
        rc=output_queued(&s,AV_NOPTS_VALUE);
    }
    assert((rc!=0)==(test>=BACKWARDS));
    if (test==CATCHUP) {
        printf("120 ms audio lead: %u decode syncs, %u VPP calls, first index %u, last %u\n",
               syncs,sent,order[0],order[sent-1]);
        fflush(stdout);
        assert(sent==N-3 && order[0]==3);
    }
    if (test==VFR || test==NO_AUDIO)
        assert(sent==N && !order[0]);
    if (test==SINGLE || test==LATE_EOF)
        assert(sent==1 && order[0]==count-1);
    if (!rc) {
        assert(syncs==count && sent+screen.dropped==count);
        for (unsigned i=0;i<sent;i++)
            assert(order[i]==count-sent+i);
    } else {
        unsigned expected=test==LAST_ERROR ? N : (test==VPP_ERROR || test==BACKWARDS);
        assert(sent==expected && !screen.dropped);
    }
    av_frame_free(&s.queued);
    for (unsigned i=0;i<N;i++) {
        assert(av_buffer_get_ref_count(refs[i])==1);
        av_buffer_unref(&refs[i]);
    }
    av_buffer_unref(&s.device);
}

static void movie(const char *path)
{
    struct n150_screen screen={.audio_clock=sample_audio,.audio=&position};
    struct decoder s={.device=av_buffer_alloc(1),.playback=1,.va=&s,
                      .consume=n150_video_screen,.opaque=&screen};
    fixture=&s;
    for (unsigned i=0;i<N;i++) {
        refs[i]=av_buffer_alloc(1);
        assert(refs[i]);
        pts[i]=base+40000*i;
    }
    assert(s.device && !decode(&s,-1,path,"h264",0));
    assert(s.stream==1 && syncs==N && sent==N-3 && screen.dropped==3);
    for (unsigned i=0;i<N;i++) {
        if (i<sent)
            assert(order[i]==i+3);
        assert(av_buffer_get_ref_count(refs[i])==1);
        av_buffer_unref(&refs[i]);
    }
    assert(!s.queued && !s.device && !s.ctx && !s.fmt);
    fixture=NULL;
    puts("H.264 CPU demux and decode, audio track, 10 h PTS, simulated VA: 36 synced, 3 dropped, 33 dispatched through EOF");
}

int main(int argc,char **argv)
{
    assert(argc==1 || argc==2);
    if (argc==2) {
        movie(argv[1]);
        return 0;
    }
    for (int i=0;i<=BAD_PTS;i++)
        check(i);
    puts("A/V lookahead: VFR, EOF, no audio, VA frame lifetime and six refusals verified");
}
