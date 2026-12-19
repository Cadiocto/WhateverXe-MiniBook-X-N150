/* Only a single CPU client, one layer, packed XRGB and ordinary malloc storage.
 * Mesa's four softpipe routines are compiled intact in soft.inc. The draw,
 * flush, reference tracking, and loader are controlled test doubles. */
#include "fixture.inc"
typedef unsigned uint;
enum {PIPE_BUFFER,PIPE_TEXTURE_2D,PIPE_TEXTURE_1D_ARRAY,PIPE_TEXTURE_2D_ARRAY,
      PIPE_TEXTURE_CUBE,PIPE_TEXTURE_CUBE_ARRAY};
#define PIPE_MAP_DONTBLOCK 64u
#define SP_REFERENCED_FOR_READ 1
#define SP_REFERENCED_FOR_WRITE 2
#define SP_FLUSH_TEXTURE_CACHE 1
#define OS_TIMEOUT_INFINITE UINT64_MAX
#define CALLOC calloc
#define CALLOC_STRUCT(t) calloc(1,sizeof(struct t))
#define FREE free
#define MAX_WIDTH 16384
#define MAX_HEIGHT 16384
#define TILE_SIZE 64
struct pipe_fence_handle;
struct screen {
    struct sw_winsys *winsys;
    void (*fence_finish)(struct screen *,void *,struct pipe_fence_handle *,uint64_t);
    void (*fence_reference)(struct screen *,struct pipe_fence_handle **,void *);
};
struct pipe_resource {
    enum pipe_format format;
    unsigned width0,height0,depth0,array_size,target,last_level;
};
struct softpipe_resource {
    struct pipe_resource base;
    struct sw_displaytarget *dt;
    unsigned stride[1],img_stride[1],timestamp;
    uint8_t *data;
};
struct pipe_box { int x,y,z,width,height,depth; };
struct pipe_transfer {
    struct pipe_resource *resource;
    unsigned level,usage,stride,layer_stride;
    struct pipe_box box;
};
struct softpipe_transfer { struct pipe_transfer base; unsigned offset; };
struct pipe_surface { struct pipe_resource *texture; int first_layer,last_layer,level,format; };
struct pipe_context {
    struct screen *screen;
    void (*texture_unmap)(struct pipe_context *,struct pipe_transfer *);
    uint32_t *target;
    unsigned pending,at,color,flushed;
};
struct softpipe_tile_cache {
    struct pipe_context *pipe;
    struct pipe_surface surface;
    int num_maps,depth_stencil;
    struct pipe_transfer **transfer;
    void **transfer_map;
    size_t clear_flags_size;
    void *clear_flags;
};
#define softpipe_screen(s) (s)
#define softpipe_resource(r) ((struct softpipe_resource *)(r))
#define softpipe_get_tex_image_offset(s,l,z) (0u)
#define pipe_resource_reference(p,r) (*(p)=(r))
#define u_minify(x,l) ((x)>>(l))
#define util_format_get_blockwidth(f) ((f)==MOCK_XRGB?1:0)
#define util_format_get_blockheight(f) util_format_get_blockwidth(f)
#define util_format_get_blocksize(f) 4
#define util_format_is_depth_or_stencil(f) 0
#define pipe_surface_width(p) (p)->texture->width0
#define pipe_surface_height(p) (p)->texture->height0
#define pipe_surface_equal(p,q) ((p)->texture==(q)->texture)
static unsigned softpipe_is_resource_referenced(struct pipe_context *p,struct pipe_resource *r,unsigned l,int layer) {
    return p->pending?SP_REFERENCED_FOR_WRITE:0;
}
static void softpipe_flush(struct pipe_context *p,unsigned flags,struct pipe_fence_handle **f) {
    assert(p->pending && !flags && f && !*f);
    p->target[p->at]=p->color;
    p->pending=0;
    p->flushed++;
}
static void *pipe_texture_map(struct pipe_context *,struct pipe_resource *,unsigned,unsigned,
                              unsigned,int,int,int,int,struct pipe_transfer **);
#include "soft.inc"
static void *pipe_texture_map(struct pipe_context *p,struct pipe_resource *r,unsigned level,unsigned layer,
                              unsigned flags,int x,int y,int w,int h,struct pipe_transfer **out){
    struct pipe_box b={x,y,layer,w,h,1};
    return softpipe_transfer_map(p,r,level,flags,&b,out);
}

/* Experimental alternative for an exactly matched, already writable transfer.
 * Not used outside this harness. Reject every other nested operation. */
struct scoped {
    struct dri_sw_winsys driver;
    struct sw_displaytarget *active;
    unsigned depth,flags;
    void *current;
};
static void *borrow(struct sw_winsys *base,struct sw_displaytarget *dt,unsigned flags){
    struct scoped *t=(struct scoped *)base;
    if(t->depth){
        if(t->active!=dt || flags!=PIPE_MAP_READ || !(t->flags&PIPE_MAP_WRITE))return NULL;
        t->depth++;
        return t->current;
    }
    void *mapped=dri_sw_displaytarget_map(base,dt,flags);
    if(mapped){t->active=dt;t->flags=flags;t->depth=1;t->current=mapped;}
    return mapped;
}
static void release(struct sw_winsys *base,struct sw_displaytarget *dt){
    struct scoped *t=(struct scoped *)base;
    assert(t->depth && t->active==dt);
    if(!--t->depth){
        dri_sw_displaytarget_unmap(base,dt);
        t->active=NULL;t->current=NULL;t->flags=0;
    }
}
static void trial(bool reuse) {
    struct dri_drawable d={0};
    struct drisw_loader_funcs ops={.get_image=get,.put_image2=put};
    struct scoped env={.driver={.lf=&ops}};
    struct sw_winsys *w=&env.driver.base;
    w->displaytarget_map=reuse?borrow:dri_sw_displaytarget_map;
    w->displaytarget_unmap=reuse?release:dri_sw_displaytarget_unmap;
    uint32_t local[1024]={0};
    for(int i=0;i<1024;i++)d.server[i]=0xff00ff;
    struct dri_sw_displaytarget dt={.width=32,.height=32,.stride=128,.fd=-1,.data=local,.front_private=&d};
    struct softpipe_resource r={.base={MOCK_XRGB,32,32,1,1,PIPE_TEXTURE_2D,0},
        .dt=(struct sw_displaytarget *)&dt,.stride={128},.img_stride={4096}};
    struct screen s={.winsys=w};
    struct pipe_context p={.screen=&s,.texture_unmap=softpipe_transfer_unmap};
    struct pipe_surface ps={.texture=&r.base},empty={0};
    struct softpipe_tile_cache cache={.pipe=&p};
    sp_tile_cache_set_surface(&cache,&ps);
    p.target=cache.transfer_map[0];
    assert(p.target==local && d.gets==1 && cache.num_maps==1);
    struct pipe_transfer *readback=NULL;
    if(reuse){
        struct sw_displaytarget *other=(struct sw_displaytarget *)&r;
        assert(!borrow(w,other,PIPE_MAP_READ) && !borrow(w,r.dt,PIPE_MAP_WRITE) && env.depth==1);
    }
    unsigned lost=0;
    for(unsigned n=0;n<10;n++){
        const unsigned positions[]={0,31,992,1023,496};
        p.pending=1;p.at=positions[n%5];p.color=0x102030+n;
        unsigned x=p.at%32,y=p.at/32;
        sp_tile_cache_set_surface(&cache,&ps);
        assert(!pipe_texture_map(&p,&r.base,0,0,PIPE_MAP_READ|PIPE_MAP_DONTBLOCK,x,y,1,1,&readback));
        assert(!readback && p.pending && p.flushed==n);
        uint32_t *v=pipe_texture_map(&p,&r.base,0,0,PIPE_MAP_READ,x,y,1,1,&readback);
        assert(p.flushed==n+1 && v==local+p.at && *v==(reuse?p.color:0xff00ff));
        lost+=(*v!=p.color);
        softpipe_transfer_unmap(&p,readback);readback=NULL;
    }
    sp_tile_cache_set_surface(&cache,&empty);
    assert(!env.depth && !cache.num_maps && r.timestamp==1 && d.puts==reuse);
    assert(d.gets==(reuse?1:11) && d.server[p.at]==(reuse?p.color:0xff00ff));
    printf("borrow=%d flushed=%u rejected=10 lost=%u/10 gets=%u puts=%u ",reuse,p.flushed,lost,d.gets,d.puts);
    d.server[0]=0x123456;
    uint32_t *v=pipe_texture_map(&p,&r.base,0,0,PIPE_MAP_READ,0,0,1,1,&readback);
    assert(v && *v==0x123456);
    softpipe_transfer_unmap(&p,readback);
    assert(!env.depth && d.puts==reuse);
    puts("next_external=PASS");
}
int main(void){trial(false);trial(true);return 0;}
