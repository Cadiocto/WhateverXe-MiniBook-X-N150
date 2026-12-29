/* SPDX-License-Identifier: MIT
 * Diagnostic clips only. Never retain a borrowed AVFrame pointer between
 * decoders. Keep exactly twelve visible Y/Cb/Cr pictures in this call.
 */
enum { REF_W=320, REF_H=192, REF_Y=REF_W*REF_H, REF_COUNT=12 };
struct clip_reference {
    unsigned count;
    struct {
        int64_t pts;
        uint8_t y[REF_Y],cb[REF_Y/4],cr[REF_Y/4];
    } picture[REF_COUNT];
};

static enum AVPixelFormat
select_reference(AVCodecContext *ctx, const enum AVPixelFormat *choices)
{
    (void)ctx;
    for (; *choices!=AV_PIX_FMT_NONE; choices++)
        if (*choices==AV_PIX_FMT_YUV420P)
            return *choices;
    return AV_PIX_FMT_NONE;
}

/* Stride alone doesn't prove the final active row fits the AVBufferRef.
 * Allow one backing buffer for all planes, but no overlapping planes.
 */
static int
clip_layout(const AVFrame *f, int nv)
{
    uintptr_t begin[3],end[3];
    if (!f || f->format!=(nv ? AV_PIX_FMT_NV12 : AV_PIX_FMT_YUV420P) ||
        f->width!=REF_W || f->height!=REF_H || f->hw_frames_ctx ||
        f->crop_top || f->crop_left || f->crop_right || f->crop_bottom ||
        f->decode_error_flags || (f->flags&AV_FRAME_FLAG_CORRUPT))
        return -1;
    for (int p=0;p<(nv?2:3);p++) {
        int cols=(!p || nv) ? REF_W : REF_W/2;
        int rows=p ? REF_H/2 : REF_H;
        if (!f->data[p] || f->linesize[p]<cols)
            return -1;
        AVBufferRef *buffer=av_frame_get_plane_buffer(f,p);
        uint64_t bytes=(uint64_t)(rows-1)*f->linesize[p]+cols;
        begin[p]=(uintptr_t)f->data[p];
        if (!buffer || !buffer->data || begin[p]<(uintptr_t)buffer->data ||
            bytes>buffer->size || begin[p]-(uintptr_t)buffer->data>buffer->size-bytes ||
            bytes>UINTPTR_MAX-begin[p])
            return -1;
        end[p]=begin[p]+bytes;
        for (int k=0;k<p;k++)
            if (begin[p]<end[k] && begin[k]<end[p])
                return -1;
    }
    return 0;
}

static int
clip_store(struct clip_reference *ref, const AVFrame *f, int64_t pts)
{
    if (ref->count>=REF_COUNT || pts!=40000LL*ref->count || clip_layout(f,0))
        return -1;
    unsigned i=ref->count;
    uint8_t *planes[]={ref->picture[i].y,ref->picture[i].cb,ref->picture[i].cr};
    for (int p=0;p<3;p++) {
        int width=p ? REF_W/2 : REF_W;
        for (int y=0;y<(p?REF_H/2:REF_H);y++)
            memcpy(planes[p]+y*width,f->data[p]+(ptrdiff_t)y*f->linesize[p],width);
    }
    ref->picture[i].pts=pts;
    ref->count++;
    return 0;
}

static int
clip_compare(const struct clip_reference *ref, unsigned i, const AVFrame *f, int64_t pts)
{
    if (!ref || ref->count!=REF_COUNT || i>=REF_COUNT ||
        ref->picture[i].pts!=pts || clip_layout(f,1))
        return -1;
    for (int y=0;y<REF_H;y++)
        if (memcmp(ref->picture[i].y+y*REF_W,f->data[0]+(ptrdiff_t)y*f->linesize[0],REF_W))
            return -1;
    for (int y=0;y<REF_H/2;y++) {
        const uint8_t *row=f->data[1]+(ptrdiff_t)y*f->linesize[1];
        for (int x=0;x<REF_W/2;x++) {
            unsigned k=y*(REF_W/2)+x;
            if (row[2*x]!=ref->picture[i].cb[k] || row[2*x+1]!=ref->picture[i].cr[k])
                return -1;
        }
    }
    return 0;
}
