// SPDX-License-Identifier: MIT
/* Real CPU reference pass, independently decoded NV12 supplied to the
 * transfer boundary. This test never opens a render node or VA display. */
#include <assert.h>
#include "decode.c"

enum { W=320, H=192, N=12, LEN=W*H*3/2 };
enum fault { GOOD, Y_HEAD, Y_END, CB_HEAD, CB_END, CR_HEAD, CR_END, UV_SWAP,
             WRONG_FRAME, TINY_Y, TINY_UV, HUGE_PITCH, ALIAS, WRONG_FORMAT,
             BAD_CROP, CORRUPT, READ_ERROR, SYNC_ERROR, NO_REFERENCE, PARTIAL,
             WRONG_STAMP, END };
static uint8_t frames[N][LEN];
static enum fault fault;
static unsigned index_now, syncs, transfers, vpp;
static struct decoder decoder;
static struct n150_screen screen;

VAStatus vaSyncSurface2(VADisplay d,VASurfaceID id,uint64_t timeout)
{
    assert(d==&decoder && id==index_now%3 && timeout==2000000000ULL);
    syncs++;
    return fault==SYNC_ERROR ? VA_STATUS_ERROR_OPERATION_FAILED : VA_STATUS_SUCCESS;
}

int av_hwframe_transfer_data(AVFrame *dst,const AVFrame *src,int flags)
{
    assert(syncs==1 && !transfers && !flags && src->format==AV_PIX_FMT_VAAPI);
    assert(dst->format==AV_PIX_FMT_NV12 && (uintptr_t)src->data[3]==index_now%3);
    transfers++;
    if (fault==READ_ERROR)
        return AVERROR(EIO);
    dst->width=W;
    dst->height=H;
    const uint8_t *input=frames[fault==WRONG_FRAME ? (index_now+1)%N : index_now];
    for (unsigned p=0;p<2;p++) {
        unsigned rows=p ? H/2 : H, pitch=W+(p?96:32), offset=p?64:16;
        size_t extent=offset+(rows-1)*pitch+W;
        dst->buf[p]=av_buffer_alloc(extent);
        assert(dst->buf[p]);
        memset(dst->buf[p]->data,p?0xa5:0x5a,extent);
        dst->data[p]=dst->buf[p]->data+offset;
        dst->linesize[p]=pitch;
        for (unsigned y=0;y<rows;y++,input+=W)
            memcpy(dst->data[p]+pitch*y,input,W);
    }
    uint8_t *y=dst->data[0],*uv=dst->data[1];
    size_t tail=(H/2-1)*dst->linesize[1]+W-2;
    switch (fault) {
    case Y_HEAD: y[0]^=1; break;
    case Y_END: y[(H-1)*dst->linesize[0]+W-1]^=1; break;
    case CB_HEAD: uv[0]^=1; break;
    case CB_END: uv[tail]^=1; break;
    case CR_HEAD: uv[1]^=1; break;
    case CR_END: uv[tail+1]^=1; break;
    case UV_SWAP:
        for (int row=0; row<H/2; row++) {
            uv=dst->data[1]+row*dst->linesize[1];
            for (int col=0;col<W;col+=2) {
                uint8_t t=uv[col];
                uv[col]=uv[col+1];
                uv[col+1]=t;
            }
        }
        break;
    case TINY_Y: dst->buf[0]->size--; break;
    case TINY_UV: dst->buf[1]->size--; break;
    case HUGE_PITCH: dst->linesize[1]=INT_MAX; break;
    case ALIAS: dst->data[1]=y; break;
    case WRONG_FORMAT: dst->format=AV_PIX_FMT_YUV420P; break;
    case BAD_CROP: dst->crop_left=2; break;
    case CORRUPT: dst->flags|=AV_FRAME_FLAG_CORRUPT; break;
    default: break;
    }
    return 0;
}

int n150_video_process(VADisplay d,const struct n150_source *src,int64_t stamp,
                       n150_video_output *consumer,void *opaque)
{
    assert(d==&decoder && transfers==1 && !vpp && !consumer && opaque==&screen);
    assert(src->reference && src->surface==index_now%3 && stamp==40000LL*index_now);
    assert(src->reference->y_stride==W+32 && src->reference->uv_stride==W+96);
    vpp++;
    return 0;
}

int n150_video_screen(void *opaque,const VADRMPRIMESurfaceDescriptor *p,int64_t stamp)
{
    (void)opaque; (void)p; (void)stamp;
    abort();
}

int n150_vpp_frame(struct n150_vpp *v,VADisplay d,const struct n150_source *src,
                   int64_t stamp,n150_video_output *consumer,void *opaque)
{
    (void)v; (void)d; (void)src; (void)stamp; (void)consumer; (void)opaque;
    abort();
}

int n150_vpp_close(struct n150_vpp *v)
{
    assert(v->phase==VPP_NEW);
    return 0;
}

static void probe(unsigned i,enum fault issue)
{
    index_now=i;
    fault=issue;
    syncs=transfers=vpp=0;
    decoder.count=i;
    decoder.last_pts=40000LL*i-1;
    AVFrame *f=av_frame_alloc();
    assert(f);
    f->hw_frames_ctx=av_buffer_allocz(sizeof(AVHWFramesContext));
    assert(f->hw_frames_ctx);
    AVHWFramesContext *pool=(void *)f->hw_frames_ctx->data;
    pool->device_ref=decoder.device;
    pool->format=f->format=AV_PIX_FMT_VAAPI;
    pool->sw_format=AV_PIX_FMT_NV12;
    f->data[3]=(void *)(uintptr_t)(i%3);
    f->width=W;
    f->height=H;
    f->best_effort_timestamp=40000LL*i;
#ifndef PRIOR
    struct clip_reference *ref=decoder.reference;
    if (issue==NO_REFERENCE)
        decoder.reference=NULL;
    if (issue==PARTIAL)
        ref->count--;
    if (issue==WRONG_STAMP)
        ref->picture[i].pts++;
#endif
    int rc=picture(&decoder,f);
    av_frame_free(&f);
    assert(syncs==1 && transfers==(issue!=SYNC_ERROR));
#ifdef PRIOR
    assert(!rc && vpp==1);
#else
    decoder.reference=ref;
    ref->count=N;
    ref->picture[i].pts=40000LL*i;
    assert(issue==GOOD ? (!rc && vpp==1) : (rc<0 && !vpp));
#endif
}

int main(int argc,char **argv)
{
    assert(argc==4);
    /* Suppress the diagnostic decoder's iHD label in this model. */
    assert(freopen("/dev/null","w",stdout));
    FILE *raw=fopen(argv[3],"rb");
    assert(raw && fread(frames,1,sizeof(frames),raw)==sizeof(frames));
    assert(fgetc(raw)==EOF && feof(raw) && !fclose(raw));
    for (size_t j=0;j<sizeof(formats)/sizeof(formats[0]);j++)
        if (!strcmp(formats[j].name,argv[1]))
            decoder.type=&formats[j];
    assert(decoder.type);
    AVStream stream={.time_base={1,1000000}};
    AVStream *streams[]={&stream};
    AVFormatContext fmt={.streams=streams};
    AVCodecContext ctx={.profile=decoder.type->profile};
    decoder.fmt=&fmt;
    decoder.ctx=&ctx;
    decoder.opaque=&screen;
    decoder.va=&decoder;
    decoder.device=av_buffer_alloc(1);
    assert(decoder.device);
#ifndef PRIOR
    struct decoder cpu={.reference=calloc(1,sizeof(struct clip_reference))};
    assert(cpu.reference && !decode(&cpu,-1,argv[2],argv[1],0));
    decoder.reference=cpu.reference;
    assert(decoder.reference->count==N);
#endif
    for (unsigned i=0;i<N;i++) {
        probe(i,GOOD);
#ifdef PRIOR
        for (enum fault f=Y_HEAD;f<=WRONG_FRAME;f++)
#else
        for (enum fault f=Y_HEAD;f<END;f++)
#endif
            probe(i,f);
    }
    av_buffer_unref(&decoder.device);
#ifdef PRIOR
    fprintf(stderr,"%s prior: %u incorrect pictures reached VPP before external verification\n",
            argv[1],N*WRONG_FRAME);
#else
    free(decoder.reference);
    fprintf(stderr,"%s fixed: %u CPU/NV12 matches, %u refused before VPP, 3 repeated slots\n",
            argv[1],N,N*(END-1));
#endif
    return 0;
}
