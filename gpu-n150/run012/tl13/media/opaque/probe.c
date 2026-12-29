// SPDX-License-Identifier: MIT
/* Real TL13 VPP client, software BGRA fixture and VA call doubles. */
#include "vpp-fixture.inc"

enum { ROW=1920*4, HEIGHT=1200, PITCH=ROW+32, OFFSET=16, IMAGE=10, BUFFER=11 };
/* No padding after the final row. Other padding is zero, unlike visible alpha. */
static uint8_t pixels[OFFSET+(HEIGHT-1)*PITCH+ROW];
static int phase, truncated;

VAStatus vaCreateBuffer(VADisplay d,VAContextID ctx,VABufferType type,
                        unsigned bytes,unsigned n,void *data,VABufferID *id)
{
    VAProcPipelineParameterBuffer *p=data;
    assert(d && ctx==CONTEXT && type==VAProcPipelineParameterBufferType &&
           bytes==sizeof(*p) && n==1 && p->surface==100);
    const VARectangle *r=p->surface_region,*o=p->output_region;
    assert(!r->x && !r->y && r->width==320 && r->height==192);
    assert(!o->x && o->y==24 && o->width==1920 && o->height==1152);
    assert(p->surface_color_standard==VAProcColorStandardBT601 &&
           p->input_color_properties.color_range==VA_SOURCE_RANGE_REDUCED &&
           p->output_color_standard==VAProcColorStandardSRGB &&
           p->output_background_color==0xff000000 &&
           p->output_color_properties.color_range==VA_SOURCE_RANGE_FULL);
    return alloc_id(PARAMS,id);
}

int vaMaxNumImageFormats(VADisplay d)
{
    assert(d && synced && !phase);
    phase=1;
    return 1;
}

VAStatus vaQueryImageFormats(VADisplay d,VAImageFormat *formats,int *n)
{
    assert(d && phase==1);
    phase=2;
    *formats=(VAImageFormat){.fourcc=VA_FOURCC_BGRA};
    *n=1;
    return VA_STATUS_SUCCESS;
}

VAStatus vaCreateImage(VADisplay d,VAImageFormat *fmt,int w,int h,VAImage *img)
{
    assert(d && phase==2 && fmt->fourcc==VA_FOURCC_BGRA && w==1920 && h==HEIGHT);
    phase=3;
    *img=(VAImage){.image_id=IMAGE,.buf=BUFFER,.format=*fmt,.width=w,.height=h,
                   .num_planes=1,.pitches={PITCH},.offsets={OFFSET},
                   .data_size=sizeof pixels-truncated};
    return VA_STATUS_SUCCESS;
}

VAStatus vaGetImage(VADisplay d,VASurfaceID surface,int x,int y,unsigned w,
                    unsigned h,VAImageID img)
{
    assert(d && !truncated && phase==3 && surface==TARGET && !x && !y &&
           w==1920 && h==HEIGHT && img==IMAGE);
    phase=4;
    return VA_STATUS_SUCCESS;
}

VAStatus vaMapBuffer(VADisplay d,VABufferID id,void **base)
{
    assert(d && phase==4 && id==BUFFER);
    phase=5;
    *base=pixels;
    return VA_STATUS_SUCCESS;
}

VAStatus vaUnmapBuffer(VADisplay d,VABufferID id)
{
    assert(d && phase==5 && id==BUFFER && fd<0);
    phase=6;
    return VA_STATUS_SUCCESS;
}

VAStatus vaDestroyImage(VADisplay d,VAImageID id)
{
    assert(d && phase==(truncated ? 3 : 6) && id==IMAGE && fd<0);
    phase=7;
    return VA_STATUS_SUCCESS;
}

static void trial(const struct n150_nv12 *nv,int accept)
{
    struct n150_source src={.surface=100,.width=320,.height=192,
        .standard=VAProcColorStandardBT601,.range=VA_SOURCE_RANGE_REDUCED,
        .reference=nv};
    fd=-1;
    seen=rendered=synced=phase=0;
    int rc=n150_video_process(&src,&src,36000000000LL,take,NULL);
    assert(!alive && !begun && synced && phase==(nv ? 7 : 0));
    assert((accept ? rc==0 : rc<0) && seen==accept && (fd>=0)==accept);
    assert(fcntl(producer,F_GETFD)>=0);
}

int main(int argc,char **argv)
{
    assert(argc==3);
    FILE *object=tmpfile(), *raw=fopen(argv[2],"rb");
    assert(object && raw);
    producer=fileno(object);
    assert(producer>=0 && !ftruncate(producer,ROW*HEIGHT));
    static uint8_t data[320*192*3/2];
    struct n150_nv12 nv={data,data+320*192,320,320};
#ifdef PRIOR
    const int missed=1;
#else
    const int missed=0;
#endif
    static const unsigned point[][3]={
        {0,24,0},{1919,1175,254},{960,600,1},{1918,25,127},
        {0,0,254},{1919,1199,0}
    };
    for (unsigned f=0;f<12;f++) {
        assert(fread(data,1,sizeof data,raw)==sizeof data);
        for (unsigned y=0;y<HEIGHT;y++)
            assert(fread(pixels+OFFSET+y*PITCH,1,ROW,stdin)==ROW);
        trial(&nv,1);
        for (unsigned i=0;i<sizeof point/sizeof point[0];i++) {
            const unsigned *p=point[i];
            uint8_t *alpha=pixels+OFFSET+p[1]*PITCH+p[0]*4+3;
            assert(*alpha==255);
            *alpha=p[2];
            trial(&nv,i<4 && missed);
            *alpha=255;
        }
        truncated=1;
        trial(&nv,0);
        trial(NULL,1); /* ordinary playback must never request image readback */
        truncated=0;
    }
    assert(fgetc(raw)==EOF && feof(raw) && fgetc(stdin)==EOF && feof(stdin));
    assert(!fclose(object) && !fclose(raw));
    printf("%s %s good=12 bad_picture_alpha_exported=%d/48 bars_rejected=24 "
           "short_rejected=12 no_readback=12\n",argv[1],missed?"before":"after",48*missed);
}
