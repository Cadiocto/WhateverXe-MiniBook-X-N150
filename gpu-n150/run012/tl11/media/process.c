// SPDX-License-Identifier: MIT
/* VPP converts the synchronized iHD decode surface to the logical desktop.
 * The existing compositor owns physical rotation and presentation. */
#include "vpp.h"
#include <va/va_vpp.h>
#include <drm_fourcc.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

enum { WIDTH=1920, HEIGHT=1200 };
int
n150_output_valid(const VADRMPRIMESurfaceDescriptor *p)
{
    if (!p || p->fourcc != VA_FOURCC_BGRA || p->width != WIDTH ||
        p->height != HEIGHT || p->num_objects != 1 || p->num_layers != 1 ||
        p->layers[0].drm_format != DRM_FORMAT_ARGB8888 ||
        p->layers[0].num_planes != 1 || p->layers[0].object_index[0] != 0 ||
        p->objects[0].fd < 0 || fcntl(p->objects[0].fd,F_GETFD) < 0 ||
        p->objects[0].drm_format_modifier == DRM_FORMAT_MOD_INVALID)
        return 0;
    uint64_t pitch=p->layers[0].pitch[0], offset=p->layers[0].offset[0];
    return pitch>=4*WIDTH && pitch<=INT_MAX && offset<=INT_MAX && !(pitch&3) && !(offset&3) &&
        offset+(HEIGHT-1)*pitch+4*WIDTH <= p->objects[0].size;
}

#define VA(call) do { VAStatus _s=(call); if (_s!=VA_STATUS_SUCCESS) { \
    fprintf(stderr,"%s: %s\n",#call,vaErrorStr(_s)); goto done; } } while(0)

static int
check_image(VADisplay va, VASurfaceID out, const struct n150_source *source)
{
    VAImage img={.image_id=VA_INVALID_ID};
    int n=vaMaxNumImageFormats(va), actual=0, rc=-1, mapped=0;
    void *base=NULL;
    if (n<1 || n>4096)
        return -1;
    VAImageFormat *formats=calloc(n,sizeof(*formats));
    if (!formats)
        return -1;
    VA(vaQueryImageFormats(va,formats,&actual));
    if (actual<1 || actual>n)
        goto done;
    for (int i=0;i<actual;i++) {
        if (formats[i].fourcc!=VA_FOURCC_BGRA)
            continue;
        VA(vaCreateImage(va,&formats[i],WIDTH,HEIGHT,&img));
        break;
    }
    if (img.image_id==VA_INVALID_ID || img.format.fourcc!=VA_FOURCC_BGRA ||
        img.width!=WIDTH || img.height!=HEIGHT || img.num_planes!=1 ||
        img.pitches[0]<WIDTH*4 || (uint64_t)img.pitches[0]*(HEIGHT-1)+
            img.offsets[0]+WIDTH*4>img.data_size)
        goto done;
    VA(vaGetImage(va,out,0,0,WIDTH,HEIGHT,img.image_id));
    VA(vaMapBuffer(va,img.buf,&base));
    mapped=1;
    if (base)
        rc=n150_check_matrix(source->reference,(uint8_t *)base+img.offsets[0],img.pitches[0],
                             source->standard,source->range);
done:
    if (mapped && vaUnmapBuffer(va,img.buf)!=VA_STATUS_SUCCESS)
        rc=-1;
    if (img.image_id!=VA_INVALID_ID && vaDestroyImage(va,img.image_id)!=VA_STATUS_SUCCESS)
        rc=-1;
    free(formats);
    return rc;
}

int
n150_output_rect(uint32_t w, uint32_t h, VARectangle *dst)
{
    if (!dst || !w || !h || w>8192 || h>8192 || ((w|h)&1))
        return -1;
    uint32_t width=WIDTH,height=HEIGHT;
    if (w*HEIGHT>=h*WIDTH)
        height=(h*WIDTH/w)&~1U;
    else
        width=(w*HEIGHT/h)&~1U;
    if (!width || !height)
        return -1;
    *dst=(VARectangle){(WIDTH-width)/2,(HEIGHT-height)/2,width,height};
    return 0;
}

int
n150_vpp_frame(struct n150_vpp *v, VADisplay va, const struct n150_source *source,
               int64_t pts, n150_video_output *consumer, void *arg)
{
    if (!v || (v->phase!=VPP_NEW &&
        (v->phase!=VPP_READY || v->va!=va || v->consumer!=consumer || v->opaque!=arg)))
        return -1;
    VABufferID params=VA_INVALID_ID;
    VADRMPRIMESurfaceDescriptor desc={0};
    VASurfaceAttrib attrs[2]={
        { .type=VASurfaceAttribPixelFormat, .flags=VA_SURFACE_ATTRIB_SETTABLE,
          .value={.type=VAGenericValueTypeInteger,.value.i=VA_FOURCC_BGRA} },
        { .type=VASurfaceAttribUsageHint, .flags=VA_SURFACE_ATTRIB_SETTABLE,
          .value={.type=VAGenericValueTypeInteger,.value.i=
                VA_SURFACE_ATTRIB_USAGE_HINT_VPP_WRITE|VA_SURFACE_ATTRIB_USAGE_HINT_EXPORT} }
    };
    VARectangle dst;
    if (!va || !source || source->surface==VA_INVALID_SURFACE || !consumer ||
        n150_output_rect(source->width,source->height,&dst) ||
        (source->standard!=VAProcColorStandardBT601 &&
         source->standard!=VAProcColorStandardBT709) ||
        (source->range!=VA_SOURCE_RANGE_REDUCED && source->range!=VA_SOURCE_RANGE_FULL) ||
        ((source->top|source->left)&1) || source->left+source->width>8192 ||
        source->top+source->height>8192 ||
        (source->reference && (source->width!=320 || source->height!=192 ||
                               source->left || source->top)))
        return -1;
    VARectangle src={source->left,source->top,source->width,source->height};
    VAProcPipelineParameterBuffer pipe={
        .surface=source->surface, .surface_region=&src,
        .surface_color_standard=source->standard,
        .input_color_properties.color_range=source->range,
        .input_color_properties.chroma_sample_location=source->chroma_siting,
        .output_region=&dst, .output_background_color=0xff000000,
        .output_color_standard=VAProcColorStandardSRGB,
        .output_color_properties.color_range=VA_SOURCE_RANGE_FULL
    };
    int rc=-1, exported=0;
    if (v->phase==VPP_NEW) {
        *v=(struct n150_vpp){.phase=VPP_ACTIVE,.va=va,.consumer=consumer,.opaque=arg,
            .config=VA_INVALID_ID,.ctx=VA_INVALID_ID,.out=VA_INVALID_SURFACE};
        VA(vaCreateConfig(va,VAProfileNone,VAEntrypointVideoProc,NULL,0,&v->config));
        VA(vaCreateSurfaces(va,VA_RT_FORMAT_RGB32,WIDTH,HEIGHT,&v->out,1,attrs,2));
        VA(vaCreateContext(va,v->config,WIDTH,HEIGHT,VA_PROGRESSIVE,&v->out,1,&v->ctx));
    } else {
        v->phase=VPP_ACTIVE;
    }
    VAContextID ctx=v->ctx;
    VASurfaceID out=v->out;
    VA(vaCreateBuffer(va,ctx,VAProcPipelineParameterBufferType,sizeof(pipe),1,&pipe,&params));
    VA(vaBeginPicture(va,ctx,out));
    VAStatus submit=vaRenderPicture(va,ctx,&params,1);
    VAStatus end=vaEndPicture(va,ctx);
    VA(submit);
    VA(end);
    VA(vaSyncSurface2(va,out,2000000000ULL));
    if (source->reference && check_image(va,out,source))
        goto done;
    VA(vaExportSurfaceHandle(va,out,VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2,
        VA_EXPORT_SURFACE_READ_ONLY|VA_EXPORT_SURFACE_COMPOSED_LAYERS,&desc));
    exported=1;
    if (n150_output_valid(&desc))
        rc=consumer(arg,&desc,pts);
done:
    if (exported) {
        for (unsigned i=0;i<desc.num_objects && i<4;i++) {
            int fd=desc.objects[i].fd, unique=fd>=0;
            for (unsigned j=0;j<i;j++)
                if (desc.objects[j].fd==fd)
                    unique=0;
            if (unique && close(fd))
                rc=-1;
        }
    }
    if (params!=VA_INVALID_ID && vaDestroyBuffer(va,params)!=VA_STATUS_SUCCESS)
        rc=-1;
    v->phase=rc ? VPP_FAILED : VPP_READY;
    return rc;
}

int
n150_vpp_close(struct n150_vpp *v)
{
    if (!v || v->phase==VPP_ACTIVE || v->phase==VPP_CLOSED)
        return -1;
    if (v->phase==VPP_NEW) {
        v->phase=VPP_CLOSED;
        return 0;
    }
    v->phase=VPP_CLOSED;
    int rc=0;
    if (v->ctx!=VA_INVALID_ID && vaDestroyContext(v->va,v->ctx)!=VA_STATUS_SUCCESS)
        rc=-1;
    if (v->out!=VA_INVALID_SURFACE && vaDestroySurfaces(v->va,&v->out,1)!=VA_STATUS_SUCCESS)
        rc=-1;
    if (v->config!=VA_INVALID_ID && vaDestroyConfig(v->va,v->config)!=VA_STATUS_SUCCESS)
        rc=-1;
    return rc;
}

int
n150_video_process(VADisplay va, const struct n150_source *source, int64_t pts,
                   n150_video_output *consumer, void *arg)
{
    /* External receivers may retain a reference after returning. Give them
     * independent output storage for every picture, as before. */
    struct n150_vpp v={0};
    int rc=n150_vpp_frame(&v,va,source,pts,consumer,arg);
    return n150_vpp_close(&v) ? -1 : rc;
}
