// SPDX-License-Identifier: MIT
/* No GPU. Check VPP submission order, crop metadata, ownership and unwind
 * under explicit call failures. A pipe models the lifetime of an export. */
#include "vpp.h"
#include <assert.h>
#include <drm_fourcc.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <errno.h>

enum step { OK, CONFIG, TARGET, CONTEXT, PARAMS, BEGIN, RENDER, END, SYNC, EXPORT,
            INVALID_DESC, CONSUMER, FREE_BUF, FREE_CTX, FREE_TARGET, FREE_CFG };
static int fail,alive,begun,rendered,synced,fd,producer[2],seen;

static unsigned allocations[5];
static struct n150_vpp *active;
static struct n150_source *input;

static int alloc_id(int n,unsigned *out)
{
    assert(n==alive+1);
    if(fail==n) return VA_STATUS_ERROR_OPERATION_FAILED;
    allocations[n]++;
    *out=++alive;
    return VA_STATUS_SUCCESS;
}
static int release(unsigned id,int site)
{
    assert(id==(unsigned)alive && !begun);
    alive--;
    return fail==site ? VA_STATUS_ERROR_OPERATION_FAILED : VA_STATUS_SUCCESS;
}
#define FAIL_AT(site) (fail==(site) ? VA_STATUS_ERROR_OPERATION_FAILED : VA_STATUS_SUCCESS)
VAStatus vaCreateConfig(VADisplay d,VAProfile profile,VAEntrypoint ep,
                        VAConfigAttrib *a,int n,VAConfigID *cfg)
{
    assert(d && profile==VAProfileNone && ep==VAEntrypointVideoProc && !a && !n);
    return alloc_id(CONFIG,cfg);
}
VAStatus vaCreateSurfaces(VADisplay d,unsigned type,unsigned w,unsigned h,
                          VASurfaceID *id,unsigned count,VASurfaceAttrib *a,unsigned n)
{
    assert(d && type==VA_RT_FORMAT_RGB32 && w==1920 && h==1200 && count==1);
    assert(n==2 && a[0].value.value.i==VA_FOURCC_BGRA);
    return alloc_id(TARGET,id);
}
VAStatus vaCreateContext(VADisplay d,VAConfigID cfg,int w,int h,int flags,
                         VASurfaceID *ids,int n,VAContextID *ctx)
{
    assert(d && cfg==CONFIG && *ids==TARGET && n==1 && w==1920 && h==1200 &&
           flags==VA_PROGRESSIVE);
    return alloc_id(CONTEXT,ctx);
}
VAStatus vaCreateBuffer(VADisplay d,VAContextID ctx,VABufferType type,
                        unsigned bytes,unsigned n,void *data,VABufferID *id)
{
    VAProcPipelineParameterBuffer *p=data;
    assert(d && ctx==CONTEXT && type==VAProcPipelineParameterBufferType &&
           bytes==sizeof(*p) && n==1 && p->surface==100);
    const VARectangle *r=p->surface_region,*o=p->output_region;
    assert(r->x==8 && r->y==4 && r->width==1920 && r->height==1080);
    assert(o->x==0 && o->y==60 && o->width==1920 && o->height==1080);
    assert(p->surface_color_standard==VAProcColorStandardBT709 &&
           p->input_color_properties.chroma_sample_location==6 &&
           p->input_color_properties.color_range==VA_SOURCE_RANGE_REDUCED &&
           p->output_color_standard==VAProcColorStandardSRGB &&
           p->output_color_properties.color_range==VA_SOURCE_RANGE_FULL);
    return alloc_id(PARAMS,id);
}
VAStatus vaBeginPicture(VADisplay d,VAContextID ctx,VASurfaceID target)
{
    assert(d && ctx==CONTEXT && target==TARGET && !begun);
    begun=fail!=BEGIN;
    return FAIL_AT(BEGIN);
}
VAStatus vaRenderPicture(VADisplay d,VAContextID ctx,VABufferID *id,int n)
{
    assert(d && ctx==CONTEXT && *id==PARAMS && n==1 && begun && !rendered);
    rendered=1;
    return FAIL_AT(RENDER);
}
VAStatus vaEndPicture(VADisplay d,VAContextID ctx)
{
    assert(d && ctx==CONTEXT && begun && rendered);
    begun=0;
    return FAIL_AT(END);
}
VAStatus vaSyncSurface2(VADisplay d,VASurfaceID target,uint64_t timeout)
{
    assert(d && target==TARGET && !begun && rendered && timeout==2000000000ULL);
    assert(fail!=RENDER && fail!=END);
    synced=fail!=SYNC;
    return FAIL_AT(SYNC);
}
VAStatus vaExportSurfaceHandle(VADisplay d,VASurfaceID target,uint32_t type,
                               uint32_t flags,void *data)
{
    assert(d && synced && target==TARGET && type==VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2);
    assert(flags==(VA_EXPORT_SURFACE_READ_ONLY|VA_EXPORT_SURFACE_COMPOSED_LAYERS));
    if(fail==EXPORT) return VA_STATUS_ERROR_OPERATION_FAILED;
    fd=dup(producer[0]);
    assert(fd>=0);
    VADRMPRIMESurfaceDescriptor *p=data;
    *p=(VADRMPRIMESurfaceDescriptor){
        .fourcc=VA_FOURCC_BGRA,.width=1920,.height=1200,
        .num_objects=fail==INVALID_DESC ? 2 : 1,.num_layers=1,
        .objects={{.fd=fd,.size=1920*1200*4,.drm_format_modifier=DRM_FORMAT_MOD_LINEAR},
                  {.fd=fd}},
        .layers={{.drm_format=DRM_FORMAT_ARGB8888,.num_planes=1,.pitch={7680}}}
    };
    return VA_STATUS_SUCCESS;
}
VAStatus vaDestroyBuffer(VADisplay d,VABufferID id)
{
    assert(d);
    if(fd>=0) assert(fcntl(fd,F_GETFD)<0 && errno==EBADF);
    return release(id,FREE_BUF);
}
VAStatus vaDestroyContext(VADisplay d,VAContextID id)
{
    assert(d);
    return release(id,FREE_CTX);
}
VAStatus vaDestroySurfaces(VADisplay d,VASurfaceID *ids,int n)
{
    assert(d && n==1);
    return release(*ids,FREE_TARGET);
}
VAStatus vaDestroyConfig(VADisplay d,VAConfigID id)
{
    assert(d);
    return release(id,FREE_CFG);
}
static int take(void *opaque,const VADRMPRIMESurfaceDescriptor *p,int64_t pts)
{
    assert(synced && p->objects[0].fd==fd && fcntl(fd,F_GETFD)>=0);
    assert(!opaque && pts==36000000000LL && !seen && fail!=INVALID_DESC);
    seen++;
    if (active) {
        assert(active->phase==VPP_ACTIVE);
        assert(n150_vpp_frame(active,input,input,pts,take,NULL)<0);
        assert(n150_vpp_close(active)<0 && alive==PARAMS);
    }
    return fail==CONSUMER ? -1 : 0;
}
int main(void)
{
    struct n150_source src={.surface=100,.width=1920,.height=1080,.left=8,.top=4,
        .standard=VAProcColorStandardBT709,.range=VA_SOURCE_RANGE_REDUCED,.chroma_siting=6};
    assert(!pipe(producer));
    for(fail=OK;fail<=FREE_CFG;fail++) {
        fd=-1;
        seen=rendered=synced=0;
        int rc=n150_video_process(&src,&src,36000000000LL,take,NULL);
        assert((rc==0)==(fail==OK));
        assert(!alive && !begun && seen==(fail==OK || fail>=CONSUMER));
        assert(fcntl(producer[0],F_GETFD)>=0 && fcntl(producer[1],F_GETFD)>=0);
    }
    struct n150_vpp v={0};
    input=&src;
    active=&v;
    fail=OK;
    for (unsigned i=CONFIG;i<=PARAMS;i++)
        allocations[i]=0;
    for (unsigned j=0;j<120;j++) {
        seen=rendered=synced=0;
        fd=-1;
        assert(!n150_vpp_frame(&v,input,input,36000000000LL,take,NULL));
        assert(alive==CONTEXT && seen==1 && v.phase==VPP_READY);
        assert(n150_vpp_frame(&v,&v,input,0,take,NULL)<0);
        assert(n150_vpp_frame(&v,input,input,0,take,input)<0);
    }
    assert(allocations[CONFIG]==1 && allocations[TARGET]==1 &&
           allocations[CONTEXT]==1 && allocations[PARAMS]==120);
    seen=rendered=synced=0;
    fd=-1;
    fail=CONSUMER;
    assert(n150_vpp_frame(&v,input,input,36000000000LL,take,NULL)<0 && seen==1);
    assert(v.phase==VPP_FAILED && n150_vpp_frame(&v,input,input,0,take,NULL)<0);
    assert(!n150_vpp_close(&v) && !alive && n150_vpp_close(&v)<0);
    assert(n150_vpp_frame(&v,input,input,0,take,NULL)<0);
    puts("Simulated VPP session: 120 frames, 1 target/context/config, 120 parameter buffers, "
         "reentry, invalid receiver and reuse after failure rejected");
    assert(!close(producer[0]) && !close(producer[1]));
    puts("Simulated VPP crop, matrix, order, export lifetime, one success and 15 failures verified");
}
