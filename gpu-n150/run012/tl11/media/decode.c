// SPDX-License-Identifier: MIT
/* Decode the TL11 short validation clips in presentation order. The hardware
 * entry point never asks FFmpeg to choose an alternate software format. */
#include "present.h"
#include "vpp.h"
#include <xf86drm.h>
#include <va/va_drm.h>
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/hwcontext_vaapi.h>
#include <libavutil/sha.h>
#include <stdio.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>

struct codec {
    const char *name;
    enum AVCodecID id;
    int profile;
    VAProfile va;
};

static const struct codec formats[]={
    {"h264",AV_CODEC_ID_H264,AV_PROFILE_H264_HIGH,VAProfileH264High},
    {"hevc",AV_CODEC_ID_HEVC,AV_PROFILE_HEVC_MAIN,VAProfileHEVCMain},
    {"vp9",AV_CODEC_ID_VP9,AV_PROFILE_VP9_0,VAProfileVP9Profile0},
    {"av1",AV_CODEC_ID_AV1,AV_PROFILE_AV1_MAIN,VAProfileAV1Profile0}
};

struct decoder {
    AVFormatContext *fmt;
    AVCodecContext *ctx;
    const struct codec *type;
    VADisplay va;
    struct n150_vpp vpp;
    AVBufferRef *device;
    n150_video_output *consume;
    void *opaque;
    unsigned count,preroll;
    int playback,stream;
    int64_t last_pts,first_pts;
    AVFrame *queued;
    struct n150_source source;
    int64_t queued_pts;
};

int
n150_video_device(int fd)
{
    drmDevicePtr d=NULL;
    if (fd<0 || drmGetNodeTypeFromFd(fd)!=DRM_NODE_RENDER ||
        drmGetDevice2(fd,DRM_DEVICE_GET_PCI_REVISION,&d) || !d)
        return -1;
    const drmPciDeviceInfo *info=d->deviceinfo.pci;
    const drmPciBusInfo *bus=d->businfo.pci;
    int ok=d->bustype==DRM_BUS_PCI && bus && info &&
        bus->domain==0 && bus->bus==0 && bus->dev==2 && bus->func==0 &&
        info->vendor_id==0x8086 && info->device_id==0x46d4 &&
        info->subvendor_id==0x1e50 && info->subdevice_id==0x8039 && !info->revision_id;
    drmFreeDevice(&d);
    return ok ? 0 : -1;
}

static enum AVPixelFormat
select_va(AVCodecContext *ctx, const enum AVPixelFormat *choices)
{
    if (ctx->hw_device_ctx)
        for (; *choices!=AV_PIX_FMT_NONE; choices++)
            if (*choices==AV_PIX_FMT_VAAPI)
                return *choices;
    return AV_PIX_FMT_NONE;
}

static int
start_va(struct decoder *s, int fd)
{
    int major=0,minor=0;
    char name[]="iHD";
    if (n150_video_device(fd) || !(s->va=vaGetDisplayDRM(fd)) ||
        vaSetDriverName(s->va,name)!=VA_STATUS_SUCCESS ||
        vaInitialize(s->va,&major,&minor)!=VA_STATUS_SUCCESS)
        return -1;
    const char *vendor=vaQueryVendorString(s->va);
    if (!vendor || !strstr(vendor,"Intel iHD driver") || major!=1 || minor<22)
        return -1;
    VAConfigAttrib fmt={ .type=VAConfigAttribRTFormat };
    if (vaGetConfigAttributes(s->va,s->type->va,VAEntrypointVLD,&fmt,1)!=VA_STATUS_SUCCESS ||
        fmt.value==VA_ATTRIB_NOT_SUPPORTED || !(fmt.value&VA_RT_FORMAT_YUV420))
        return -1;
    s->device=av_hwdevice_ctx_alloc(AV_HWDEVICE_TYPE_VAAPI);
    if (!s->device)
        return -1;
    AVHWDeviceContext *dev=(AVHWDeviceContext *)s->device->data;
    ((AVVAAPIDeviceContext *)dev->hwctx)->display=s->va;
    if (av_hwdevice_ctx_init(s->device)<0)
        return -1;
    s->ctx->get_format=select_va;
    s->ctx->hw_device_ctx=av_buffer_ref(s->device);
    if (!s->ctx->hw_device_ctx)
        return -1;
    fprintf(stderr,"VA %d.%d %s VLD profile %d, 8086:46d4\n",major,minor,vendor,s->type->va);
    return 0;
}

/* Hash only the active bytes. Canonical output is 8-bit Y, Cb, Cr. */
static int
digest(const AVFrame *f, int64_t pts, int hardware)
{
    int nv=f->format==AV_PIX_FMT_NV12;
    if ((!nv && f->format!=AV_PIX_FMT_YUV420P) || f->width!=320 || f->height!=192 ||
        !f->data[0] || !f->data[1] || f->linesize[0]<320 ||
        f->linesize[1]<(nv?320:160) || (!nv && (!f->data[2] || f->linesize[2]<160)))
        return -1;
    struct AVSHA *sha=av_sha_alloc();
    if (!sha)
        return -1;
    av_sha_init(sha,256);
    for (int p=0;p<3;p++) {
        int idx=nv && p ? 1 : p;
        for (int y=0;y<(p?96:192);y++) {
            const uint8_t *row=f->data[idx]+(ptrdiff_t)y*f->linesize[idx];
            uint8_t chroma[160];
            if (nv && p) {
                for (int x=0;x<160;x++)
                    chroma[x]=row[2*x+p-1];
                row=chroma;
            }
            av_sha_update(sha,row,p?160:320);
        }
    }
    uint8_t hash[32];
    av_sha_final(sha,hash);
    av_free(sha);
    printf("%s %lld ",hardware?"iHD":"CPU",(long long)pts);
    for (unsigned i=0;i<32;i++)
        printf("%02x",hash[i]);
    return putchar('\n')==EOF ? -1 : 0;
}

/* Hardware frames keep top/left crop metadata after FFmpeg applies the
 * right and bottom edges. Preserve the active area and the chroma origin. */
static int
frame_source(const AVFrame *f, struct n150_source *src)
{
    static const uint8_t siting[]={
        [AVCHROMA_LOC_UNSPECIFIED]=VA_CHROMA_SITING_UNKNOWN,
        [AVCHROMA_LOC_LEFT]=VA_CHROMA_SITING_HORIZONTAL_LEFT|VA_CHROMA_SITING_VERTICAL_CENTER,
        [AVCHROMA_LOC_CENTER]=VA_CHROMA_SITING_HORIZONTAL_CENTER|VA_CHROMA_SITING_VERTICAL_CENTER,
        [AVCHROMA_LOC_TOPLEFT]=VA_CHROMA_SITING_HORIZONTAL_LEFT|VA_CHROMA_SITING_VERTICAL_TOP,
        [AVCHROMA_LOC_TOP]=VA_CHROMA_SITING_HORIZONTAL_CENTER|VA_CHROMA_SITING_VERTICAL_TOP,
        [AVCHROMA_LOC_BOTTOMLEFT]=VA_CHROMA_SITING_HORIZONTAL_LEFT|VA_CHROMA_SITING_VERTICAL_BOTTOM,
        [AVCHROMA_LOC_BOTTOM]=VA_CHROMA_SITING_HORIZONTAL_CENTER|VA_CHROMA_SITING_VERTICAL_BOTTOM
    };
    if (f->width<=0 || f->height<=0 || f->width>8192 || f->height>8192 ||
        f->crop_left>=(size_t)f->width || f->crop_top>=(size_t)f->height ||
        f->crop_right || f->crop_bottom ||
        ((f->width|f->height|f->crop_top|f->crop_left)&1) ||
        (unsigned)f->chroma_location>=sizeof(siting)/sizeof(siting[0]) ||
        (unsigned)f->color_range>=AVCOL_RANGE_NB ||
        f->color_trc==AVCOL_TRC_SMPTE2084 || f->color_trc==AVCOL_TRC_ARIB_STD_B67 ||
        f->color_primaries==AVCOL_PRI_BT2020)
        return -1;
    *src=(struct n150_source){
        .left=f->crop_left,.top=f->crop_top,
        .width=f->width-f->crop_left,.height=f->height-f->crop_top,
        .chroma_siting=siting[f->chroma_location],
        .range=f->color_range==AVCOL_RANGE_JPEG?VA_SOURCE_RANGE_FULL:VA_SOURCE_RANGE_REDUCED
    };
    switch (f->colorspace) {
    case AVCOL_SPC_SMPTE170M: case AVCOL_SPC_BT470BG:
        src->standard=VAProcColorStandardBT601;
        break;
    case AVCOL_SPC_BT709:
        src->standard=VAProcColorStandardBT709;
        break;
    case AVCOL_SPC_UNSPECIFIED:
        src->standard=src->height>576?VAProcColorStandardBT709:VAProcColorStandardBT601;
        break;
    default:
        return -1;
    }
    return 0;
}

/* Only the built-in screen with external audio can discard late pictures.
 * Keep one validated VA frame until its successor is decoded. This gives
 * the actual end of its display interval, including sparse VFR timestamps.
 * A retained VASurfaceID alone would not keep the decoder pool slot live. */
static int
prepare_queue(struct decoder *s)
{
    if (s->playback && s->consume==n150_video_screen && s->opaque &&
        ((struct n150_screen *)s->opaque)->audio_clock) {
        s->queued=av_frame_alloc();
        if (!s->queued)
            return -1;
        s->ctx->extra_hw_frames=1;
    }
    return 0;
}

static int
dispatch(struct decoder *s,const struct n150_source *src,int64_t pts)
{
    /* The screen has waited for the consumer GLsync and destroyed the input
     * EGLImage before success. X still owns only a separate rotated BO. */
    if (s->consume==n150_video_screen)
        return n150_vpp_frame(&s->vpp,s->va,src,pts,s->consume,s->opaque);
    return n150_video_process(s->va,src,pts,s->consume,s->opaque);
}

static int
output_queued(struct decoder *s, int64_t next_pts)
{
    if (!s->queued || !s->queued->hw_frames_ctx)
        return 0;
    struct n150_screen *screen=s->opaque;
    int64_t clock;
    if (next_pts!=AV_NOPTS_VALUE && n150_audio_sample(screen,&clock))
        return -1;
    /* Never drop the final frame. Its duration may be unknown. */
    if (next_pts!=AV_NOPTS_VALUE && clock>=next_pts)
        screen->dropped++;
    else {
        /* Only the built-in synchronous screen consumes this deadline.
         * Clear it even on failure. A fresh seek cannot inherit it. */
        screen->next_pts=next_pts==AV_NOPTS_VALUE ? 0 : next_pts;
        int rc=dispatch(s,&s->source,s->queued_pts);
        screen->next_pts=0;
        if (rc)
            return -1;
    }
    av_frame_unref(s->queued);
    return 0;
}

static int
picture(struct decoder *s, AVFrame *f)
{
    struct n150_source src;
    if (frame_source(f,&src) || (f->flags&AV_FRAME_FLAG_INTERLACED) ||
        (f->sample_aspect_ratio.num && f->sample_aspect_ratio.num!=f->sample_aspect_ratio.den) ||
        (!s->playback && (src.left || src.top || src.width!=320 || src.height!=192 ||
            src.standard!=VAProcColorStandardBT601 || src.range!=VA_SOURCE_RANGE_REDUCED ||
            s->count>=12)) ||
        f->best_effort_timestamp==AV_NOPTS_VALUE ||
        f->decode_error_flags || (f->flags&AV_FRAME_FLAG_CORRUPT) ||
        s->ctx->profile!=s->type->profile)
        return -1;
    int64_t pts=av_rescale_q(f->best_effort_timestamp,s->fmt->streams[s->stream]->time_base,
                             (AVRational){1,1000000});
    if (pts<0 || (s->count && pts<=s->last_pts) || s->count==UINT_MAX ||
        (!s->playback && pts!=40000LL*s->count))
        return -1;
    s->last_pts=pts;
    s->count++;
    if (s->va) {
        if (f->format!=AV_PIX_FMT_VAAPI || !f->hw_frames_ctx)
            return -1;
        AVHWFramesContext *pool=(AVHWFramesContext *)f->hw_frames_ctx->data;
        if (!pool->device_ref || pool->device_ref->data!=s->device->data ||
            pool->format!=AV_PIX_FMT_VAAPI || pool->sw_format!=AV_PIX_FMT_NV12)
            return -1;
        VASurfaceID id=(VASurfaceID)(uintptr_t)f->data[3];
        if (id==VA_INVALID_SURFACE || vaSyncSurface2(s->va,id,2000000000ULL)!=VA_STATUS_SUCCESS)
            return -1;
        src.surface=id;
    }
    /* Seek lands at a random-access point. Validate and synchronize every
     * reference picture, but never queue or present one before the cut. */
    if (pts<s->first_pts) {
        s->preroll++;
        return 0;
    }
    if (!s->va)
        return digest(f,pts,0);
    if (s->queued) {
        if (output_queued(s,pts))
            return -1;
        s->source=src;
        s->queued_pts=pts;
        av_frame_move_ref(s->queued,f);
        return 0;
    }
    if (s->playback)
        return dispatch(s,&src,pts);
    AVFrame *copy=av_frame_alloc();
    if (!copy)
        return -1;
    copy->format=AV_PIX_FMT_NV12;
    int rc=av_hwframe_transfer_data(copy,f,0);
    if (!rc)
        rc=digest(copy,pts,1);
    if (!rc && copy->format==AV_PIX_FMT_NV12) {
        struct n150_nv12 nv={copy->data[0],copy->data[1],
                              copy->linesize[0],copy->linesize[1]};
        src.reference=&nv;
        rc=n150_video_process(s->va,&src,pts,s->consume,s->opaque);
    } else {
        rc=-1;
    }
    av_frame_free(&copy);
    return rc;
}

static int
decode(struct decoder *s, int fd, const char *path, const char *name, int hardware)
{
    AVPacket *pkt=NULL;
    AVFrame *frame=NULL;
    int rc=-1;
    for (size_t i=0;i<sizeof(formats)/sizeof(formats[0]);i++)
        if (!strcmp(name,formats[i].name))
            s->type=&formats[i];
    if (!s->type || avformat_open_input(&s->fmt,path,NULL,NULL)<0 ||
        (!s->playback && s->fmt->nb_streams!=1))
        goto done;
    s->stream=-1;
    for (unsigned i=0;i<s->fmt->nb_streams;i++) {
        const AVStream *stream=s->fmt->streams[i];
        if (stream->codecpar->codec_type!=AVMEDIA_TYPE_VIDEO)
            continue;
        if (s->stream!=-1 || i>INT_MAX || stream->codecpar->codec_id!=s->type->id ||
            stream->time_base.num<=0 || stream->time_base.den<=0)
            goto done;
        s->stream=(int)i;
    }
    if (s->stream<0)
        goto done;
    const AVCodec *codec=hardware ? avcodec_find_decoder_by_name(name) :
                                    avcodec_find_decoder(s->type->id);
    if (!codec || codec->id!=s->type->id || !(s->ctx=avcodec_alloc_context3(codec)) ||
        avcodec_parameters_to_context(s->ctx,s->fmt->streams[s->stream]->codecpar)<0)
        goto done;
    s->ctx->thread_count=1;
    s->ctx->err_recognition=AV_EF_EXPLODE;
    s->ctx->pkt_timebase=s->fmt->streams[s->stream]->time_base;
    if (prepare_queue(s) || (hardware && start_va(s,fd)) ||
        avcodec_open2(s->ctx,codec,NULL)<0 ||
        !(pkt=av_packet_alloc()) || !(frame=av_frame_alloc()))
        goto done;
    if (s->first_pts) {
        AVRational time_base=s->fmt->streams[s->stream]->time_base;
        int64_t cut=av_rescale_q_rnd(s->first_pts,AV_TIME_BASE_Q,time_base,AV_ROUND_DOWN);
        /* A new decoder and an empty lookahead for every seek. Do not mix
         * frames, audio history or VA pool references across timelines. */
        if (!s->playback || cut<0 ||
            av_seek_frame(s->fmt,s->stream,cut,AVSEEK_FLAG_BACKWARD)<0)
            goto done;
        avcodec_flush_buffers(s->ctx);
    }
    for (;;) {
        int input=av_read_frame(s->fmt,pkt);
        int eof=input==AVERROR_EOF;
        /* Audio belongs to the caller's independent clock and decoder. */
        if (!input && s->playback && pkt->stream_index!=s->stream) {
            av_packet_unref(pkt);
            continue;
        }
        if ((!eof && (input<0 || pkt->stream_index!=s->stream || (pkt->flags&AV_PKT_FLAG_CORRUPT))) ||
            avcodec_send_packet(s->ctx,eof?NULL:pkt)<0)
            goto done;
        av_packet_unref(pkt);
        for (;;) {
            int got=avcodec_receive_frame(s->ctx,frame);
            if (got==AVERROR(EAGAIN) && !eof)
                break;
            if (got==AVERROR_EOF && eof) {
                int complete=s->playback ? s->count>s->preroll && !output_queued(s,AV_NOPTS_VALUE) :
                    (s->count==12 && !fflush(stdout));
                rc=complete ? 0 : -1;
                goto done;
            }
            if (got<0 || picture(s,frame))
                goto done;
            av_frame_unref(frame);
        }
    }
done:
    if (n150_vpp_close(&s->vpp))
        rc=-1;
    av_frame_free(&s->queued);
    av_frame_free(&frame);
    av_packet_free(&pkt);
    avcodec_free_context(&s->ctx);
    av_buffer_unref(&s->device);
    if (s->va && vaTerminate(s->va)!=VA_STATUS_SUCCESS)
        rc=-1;
    avformat_close_input(&s->fmt);
    return rc;
}

int
n150_video_clip(int fd, const char *path, const char *codec,
                n150_video_output *consume, void *arg)
{
    struct decoder s={.consume=consume,.opaque=arg};
    if (consume==n150_video_screen && !n150_screen_bound(arg))
        return -1;
    return fd<0 || !path || !codec || !consume ? -1 : decode(&s,fd,path,codec,1);
}

int
n150_video_play(int fd, const char *path, const char *codec,
                n150_video_output *consume, void *arg)
{
    return n150_video_play_from(fd,path,codec,0,consume,arg);
}

int
n150_video_play_from(int fd, const char *path, const char *codec, int64_t first_pts_us,
                     n150_video_output *consume, void *arg)
{
    struct decoder s={.playback=1,.consume=consume,.opaque=arg,.first_pts=first_pts_us};
    if (fd<0 || !path || !codec || !consume || first_pts_us<0)
        return -1;
    if (consume==n150_video_screen) {
        struct n150_screen *screen=arg;
        if (!n150_screen_bound(screen) || screen->submitted || screen->dropped ||
            screen->next_pts || screen->dropped_ready ||
            screen->input || !screen->frame || screen->frame->phase!=N150_FREE)
            return -1;
    }
    return decode(&s,fd,path,codec,1);
}

#ifdef N150_MEDIA_TEST
static int
receipt(void *arg, const VADRMPRIMESurfaceDescriptor *p, int64_t pts)
{
    (void)arg;
    fprintf(stderr,"VPP BGRA PRIME %lld %ux%u\n",(long long)pts,p->width,p->height);
    return 0;
}

int
main(int argc, char **argv)
{
    struct decoder s={0};
    if (argc==2 && !strcmp(argv[1],"--test-metadata")) {
        AVFrame f={.width=1928,.height=1088,.crop_left=8,.crop_top=8,
            .chroma_location=AVCHROMA_LOC_LEFT,.colorspace=AVCOL_SPC_UNSPECIFIED,
            .color_range=AVCOL_RANGE_JPEG};
        struct n150_source src;
        if (frame_source(&f,&src) || src.left!=8 || src.top!=8 ||
            src.width!=1920 || src.height!=1080 || src.standard!=VAProcColorStandardBT709 ||
            src.range!=VA_SOURCE_RANGE_FULL ||
            src.chroma_siting!=(VA_CHROMA_SITING_HORIZONTAL_LEFT|VA_CHROMA_SITING_VERTICAL_CENTER))
            return 1;
        f.crop_top=7;
        if (!frame_source(&f,&src))
            return 1;
        f.crop_top=1088;
        if (!frame_source(&f,&src))
            return 1;
        f.crop_top=8;
        f.color_trc=AVCOL_TRC_SMPTE2084;
        if (!frame_source(&f,&src))
            return 1;
        f.color_trc=AVCOL_TRC_ARIB_STD_B67;
        if (!frame_source(&f,&src))
            return 1;
        puts("Active crop, BT.709 full range, chroma siting and HDR refusals verified");
        return 0;
    }
    if (argc==5 && !strcmp(argv[1],"--cpu-seek")) {
        char *end=NULL;
        errno=0;
        s.first_pts=strtoll(argv[4],&end,10);
        if (errno || !*argv[4] || *end || s.first_pts<0)
            return 2;
        s.playback=1;
        return decode(&s,-1,argv[3],argv[2],0)!=0;
    }
    if (argc!=4)
        return 2;
    if (!strcmp(argv[1],"--cpu-playback")) {
        s.playback=1;
        return decode(&s,-1,argv[3],argv[2],0)!=0;
    }
    if (!strcmp(argv[1],"--cpu-reference"))
        return decode(&s,-1,argv[3],argv[2],0)!=0;
    if (!strcmp(argv[1],"--ihd-fd3"))
        return n150_video_clip(3,argv[3],argv[2],receipt,NULL)!=0;
    return 2;
}
#endif
