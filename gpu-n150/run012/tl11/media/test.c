// SPDX-License-Identifier: MIT
/* No GPU requests. File handles are only used for descriptor shape checks. */
#include "present.h"
#include <assert.h>
#include <drm_fourcc.h>
#include <stdio.h>
#include <unistd.h>

#define REJECT(member, value) do { \
    VADRMPRIMESurfaceDescriptor bad=p; bad.member=(value); \
    assert(!n150_output_valid(&bad)); \
} while (0)

int
main(void)
{
    int fd[2];
    assert(pipe(fd)==0);
    VADRMPRIMESurfaceDescriptor p={
        .fourcc=VA_FOURCC_BGRA, .width=1920, .height=1200,
        .num_objects=1, .num_layers=1,
        .objects={{.fd=fd[0],.size=1920*1200*4,.drm_format_modifier=DRM_FORMAT_MOD_LINEAR}},
        .layers={{.drm_format=DRM_FORMAT_ARGB8888,.num_planes=1,.pitch={7680}}}
    };
    assert(n150_output_valid(&p));
    assert(!n150_output_valid(NULL));
    REJECT(fourcc,VA_FOURCC_RGBA);
    REJECT(width,1200);
    REJECT(height,1920);
    REJECT(num_objects,0);
    REJECT(num_objects,2);
    REJECT(num_layers,2);
    REJECT(objects[0].fd,-1);
    REJECT(objects[0].size,1920*1200*4-1);
    REJECT(objects[0].drm_format_modifier,DRM_FORMAT_MOD_INVALID);
    REJECT(layers[0].drm_format,DRM_FORMAT_ABGR8888);
    REJECT(layers[0].num_planes,2);
    REJECT(layers[0].object_index[0],1);
    REJECT(layers[0].pitch[0],7676);
    REJECT(layers[0].pitch[0],UINT32_MAX);
    REJECT(layers[0].offset[0],UINT32_MAX-3);
    REJECT(layers[0].offset[0],4);
    p.objects[0].size+=4096;
    REJECT(layers[0].offset[0],1);
    REJECT(layers[0].pitch[0],7681);
    p.layers[0].offset[0]=4096;
    assert(n150_output_valid(&p));
    struct n150_screen s={0};
    assert(n150_video_begin(&s,NULL,NULL,NULL,NULL)==-1);
    assert(n150_video_screen(&s,&p,0)==-1);
    assert(n150_video_finish(&s)==-1);
    assert(n150_video_device(fd[0])==-1);
    assert(close(fd[0])==0 && close(fd[1])==0);
    assert(!n150_output_valid(&p));
    VARectangle r;
    assert(n150_output_rect(320,192,&r)==0 && !r.x && r.y==24 &&
        r.width==1920 && r.height==1152);
    assert(n150_output_rect(3840,2160,&r)==0 && !r.x && r.y==60 &&
        r.width==1920 && r.height==1080);
    assert(n150_output_rect(1200,1920,&r)==0 && r.x==585 && !r.y &&
        r.width==750 && r.height==1200);
    assert(n150_output_rect(0,1200,&r)==-1);
    assert(n150_output_rect(1921,1200,&r)==-1);
    assert(n150_output_rect(8192,2,&r)==-1);
    assert(n150_output_rect(UINT32_MAX,UINT32_MAX,&r)==-1);
    puts("PRIME format, bounds, stale handles, absent context and aspect fit verified");
    return 0;
}
