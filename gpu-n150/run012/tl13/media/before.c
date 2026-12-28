// SPDX-License-Identifier: MIT
/* Reproduce the TL11 false accepts without any display, VA driver or GPU. */
#include "present.h"
#include <assert.h>
#include <stdio.h>
#include <unistd.h>
#include <drm_fourcc.h>

int main(void)
{
    FILE *object=tmpfile();
    assert(object);
    const int fd=fileno(object);
    VADRMPRIMESurfaceDescriptor p={
        .fourcc=VA_FOURCC_BGRA, .width=1920, .height=1200,
        .num_objects=1, .num_layers=1,
        .objects={{.fd=fd,.size=1920*1200*4,.drm_format_modifier=DRM_FORMAT_MOD_LINEAR}},
        .layers={{.drm_format=DRM_FORMAT_ARGB8888,.num_planes=1,.pitch={7680}}}
    };
    assert(n150_output_valid(&p));
    assert(!ftruncate(fd,9215999) && n150_output_valid(&p));
    assert(!ftruncate(fd,9216000));
    p.objects[0].size++;
    assert(n150_output_valid(&p));
    assert(!fclose(object));
    puts("TL11 accepted empty, one byte short and overstated VPP exports.");
}
