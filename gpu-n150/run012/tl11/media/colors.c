// SPDX-License-Identifier: MIT
#include "media.h"
#include <stddef.h>
#include <stdlib.h>

static int
channel(int value)
{
    return value<=0 ? 0 : value>=255*256 ? 255 : (value+128)/256;
}

/* Probe flat areas of the 6x test clip, away from chroma interpolation
 * boundaries. The 24-row black bars, opaque alpha and channel ordering must
 * survive the conversion. Do not equate this sampled test with a full hash. */
int
n150_check_colors(const struct n150_nv12 *src, const uint8_t *base, uint32_t stride)
{
    return n150_check_matrix(src,base,stride,VAProcColorStandardBT601,VA_SOURCE_RANGE_REDUCED);
}

int
n150_check_matrix(const struct n150_nv12 *src, const uint8_t *base, uint32_t stride,
                  VAProcColorStandardType standard, uint8_t range)
{
    unsigned count=0, saturated=0;
    if (!src || !src->y || !src->uv || !base || stride<1920*4 ||
        src->y_stride<320 || src->uv_stride<320 ||
        (standard!=VAProcColorStandardBT601 && standard!=VAProcColorStandardBT709) ||
        (range!=VA_SOURCE_RANGE_REDUCED && range!=VA_SOURCE_RANGE_FULL))
        return -1;
    /* Coefficients scaled by 256, in B(U), G(U), G(V), R(V) order. */
    static const int coeff[2][2][4]={
        {{516,100,208,409},{454,88,183,359}},
        {{541,55,136,459},{475,48,120,403}}
    };
    int full=range==VA_SOURCE_RANGE_FULL;
    const int *c=coeff[standard==VAProcColorStandardBT709][full];
    for (unsigned row=0;row<48;row++) {
        unsigned y=row<24 ? row : 1152+row;
        for (unsigned x=0;x<1920;x++) {
            const uint8_t *b=base+(size_t)y*stride+x*4;
            if (b[0]>2 || b[1]>2 || b[2]>2 || b[3]!=255)
                return -1;
        }
    }
    for (unsigned y=4;y<188;y+=4)
        for (unsigned x=4;x<316;x+=4) {
            const uint8_t *lum=src->y+(size_t)y*src->y_stride+x;
            const uint8_t *uv=src->uv+(size_t)(y/2)*src->uv_stride+x;
            int flat=1;
            for (int j=-2;j<=2;j++)
                for (int i=-2;i<=2;i++) {
                    const uint8_t *v=uv+(ptrdiff_t)j*src->uv_stride+2*i;
                    if (abs((int)lum[(ptrdiff_t)j*src->y_stride+i]-*lum)>1 ||
                        abs((int)v[0]-uv[0])>1 || abs((int)v[1]-uv[1])>1)
                        flat=0;
                }
            if (!flat)
                continue;
            const uint8_t *b=base+(size_t)(24+6*y+3)*stride+(6*x+3)*4;
            int l=full ? 256*(int)*lum : 298*((int)*lum-16);
            int u=(int)uv[0]-128, v=(int)uv[1]-128;
            if (abs(b[0]-channel(l+c[0]*u))>5 || abs(b[1]-channel(l-c[1]*u-c[2]*v))>5 ||
                abs(b[2]-channel(l+c[3]*v))>5 || b[3]!=255)
                return -1;
            count++;
            saturated+=abs(u-v)>60;
        }
    return count>=32 && saturated>=8 ? 0 : -1;
}
