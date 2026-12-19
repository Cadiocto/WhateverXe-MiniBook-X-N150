/* Bounded metadata parser and in-memory graph. No host ops, timers, panel
 * commands, ioctls or register access. Only the marked synthetic fixture is
 * accepted. Native compilation uses i915's types in the BIOS parser TU. */
#ifndef OI_PANEL12_H
#define OI_PANEL12_H
#ifndef OI_NATIVE12
#include <stdint.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
#else
_Static_assert(sizeof(struct mipi_config)==122 && sizeof(struct mipi_pps_data)==10,"link layout");
_Static_assert(sizeof(struct bdb_mipi_config)==822 && sizeof(struct bdb_lfp_backlight)==305,"blocks");
_Static_assert(__builtin_offsetof(struct bdb_lfp_backlight,brightness_level)==129,"levels");
_Static_assert(__builtin_offsetof(struct bdb_lfp_backlight,brightness_min_level)==193,"minimum");
_Static_assert(__builtin_offsetof(struct bdb_mipi_config,pps)==732,"PPS");
_Static_assert(sizeof(struct generic_dtd_entry)==28 && MIPI_SEQ_MAX==12 &&
               MIPI_SEQ_POWER_ON==10 && MIPI_SEQ_ELEM_DELAY==2,"sequence layout");
#endif

struct route12 {
    u32 hz_pwm,initial,minimum,low,clock_khz,slot,pps_us[5];
    u32 offset[12],wait_us[12],duration;
    u8 timing[28];
};
static u32 le16_12(const u8 *p) {return (u32)p[0] | ((u32)p[1]<<8);}
static u32 le32_12(const u8 *p) {return le16_12(p) | (le16_12(p+2)<<16);}
static const u8 order12[]={10,1,2,3,6,7,4,5,11};

static int parse_sequences12(const u8 *src,u32 size,struct route12 *r) {
    u32 mask=0,i=10;
    if(size<11 || src[0]!=3 || le32_12(src+1)!=size-5 || src[5]!=r->slot ||
       le32_12(src+6)!=size-10 || src[size-1])return 0;
    while(i<size-1) {
        if(size-1-i<5)return 0;
        u32 code=src[i],len=le32_12(src+i+1);
        if(!code || code>=12 || code==8 || code==9 || (mask&(1u<<code)))return 0;
        mask|=1u<<code;
        r->offset[code]=i;
        i+=5;
        if(len<7 || len>size-1-i || (len-1)%6 || src[i+len-1])return 0;
        u32 end=i+len-1;
        for(;i<end;i+=6) {
            if(src[i]!=2 || src[i+1]!=4)return 0;
            u32 us=le32_12(src+i+2);
            if(!us || us>5000000-r->duration)return 0;
            r->duration+=us;
            r->wait_us[code]+=us;
        }
        ++i;
    }
    for(i=0;i<sizeof(order12);i++)if(!r->wait_us[order12[i]])return 0;
    return 1;
}

static int parse12(const u8 *blob,u32 length,struct route12 *out) {
    struct route12 r={0};
    const u8 *block[59]={0};
    u32 size[59]={0},i=0,sum=0;
    if(!blob || !out || length<70 || length>65535 ||
       memcmp(blob,"$VBT synthetic",14) || le16_12(blob+22)!=48 ||
       le16_12(blob+24)!=length || le32_12(blob+28)!=48 ||
       memcmp(blob+48,"BIOS_DATA_BLOCK ",16) || le16_12(blob+64)!=256 ||
       le16_12(blob+66)!=22 || le16_12(blob+68)!=length-48)return 0;
    for(i=0;i<length;i++)sum+=blob[i];
    if(sum&255)return 0;
    i=70;
    while(i<length) {
        if(length-i<3)return 0;
        u32 k=blob[i],n=le16_12(blob+i+1);
        if(k!=2 && k!=40 && k!=43 && k!=52 && k!=53 && k!=58)return 0;
        if(block[k])return 0;
        i+=3;
        if(k==53) {
            if(length-i<5 || blob[i]!=3 || le32_12(blob+i+1)>length-i-5)return 0;
            n=5+le32_12(blob+i+1);
        }
        if(!n || n>length-i)return 0;
        size[k]=n;block[k]=blob+i;i+=n;
    }
    if(size[2]!=45 || size[40]!=2 || size[43]!=305 || size[52]!=822 ||
       size[53]<11 || size[58]!=170)return 0;
    const u8 *child=block[2]+5;
    if(child[-1]!=40 || le16_12(child)!=8 || le16_12(child+2)!=0x1400 ||
       child[16]!=21 || block[40][1]!=255 || block[40][0]>=6)return 0;
    for(i=4;i<40;i++)if(i!=16 && child[i])return 0;
    u32 slot=r.slot=block[40][0];
    const u8 *cfg=block[52]+122*slot,*lamp=block[43],*dtd=block[58]+2+28*slot;
    if(le16_12(cfg)!=0x1234+slot || le32_12(cfg+2)!=0xd290 || le16_12(cfg+6)!=12)return 0;
    for(i=8;i<122;i++)if(cfg[i])return 0;
    for(i=0;i<5;i++){
        r.pps_us[i]=100*le16_12(block[52]+732+10*slot+2*i);
        if(!r.pps_us[i] || r.pps_us[i]>5000000)return 0;
    }
    if(lamp[0]!=6 || (lamp[1+slot*6]&~4u)!=2 || lamp[113+slot]!=2 ||
       lamp[257+slot]!=8 || le16_12(lamp+131+4*slot) || le16_12(lamp+195+4*slot))return 0;
    r.hz_pwm=le16_12(lamp+2+6*slot);
    r.low=!!(lamp[1+slot*6]&4);
    r.initial=le16_12(lamp+129+4*slot);
    r.minimum=le16_12(lamp+193+4*slot);
    if(!r.hz_pwm || !r.minimum || r.minimum>64 || r.initial<r.minimum || r.initial>255)return 0;
    r.clock_khz=le32_12(dtd);
    if(le16_12(block[58])!=28 || !r.clock_khz || le16_12(dtd+4)!=1200 ||
       le16_12(dtd+12)!=1920 || le32_12(dtd+24)!=0)return 0;
    for(i=4;i<=12;i+=8) {
        u32 blank=le16_12(dtd+i+2),front=le16_12(dtd+i+4),sync=le16_12(dtd+i+6);
        if(!sync || !front || front+sync>=blank || blank+le16_12(dtd+i)>65536)return 0;
    }
    for(i=0;i<28;i++)r.timing[i]=dtd[i];
    if(!parse_sequences12(block[53],size[53],&r))return 0;
    *out=r;
    return 1;
}

struct graph12 {
    struct route12 route;
    u64 generation,seq,pending,elapsed;
    u32 nodes,index,rotation,saved,period,duty,target;
    int held,stopping,restored;
};
#ifdef OI_NATIVE12
/* Compile-only projection. Nothing is registered with the DRM core. */
static int native_projection12(struct graph12 *g,const struct drm_encoder *enc,
                             const struct drm_connector *conn,const struct drm_display_mode *mode) {
    return enc && conn && mode && g->held && !g->stopping && g->nodes==3 &&
        enc->dev && enc->dev==conn->dev && conn->encoder==enc &&
        enc->encoder_type==DRM_MODE_ENCODER_DSI && conn->connector_type==DRM_MODE_CONNECTOR_DSI &&
        mode->hdisplay==1200 && mode->vdisplay==1920 && mode->clock==g->route.clock_khz;
}
#endif
static int init12(struct graph12 *g,const u8 *blob,u32 n,u64 generation,
                  u32 owner,u32 period,u32 saved) {
    struct graph12 local={0};
    if(!g || g->held || !generation || generation<=g->generation ||
       (owner!=1 && owner!=2) || !period || period==~0u || saved>period ||
       !parse12(blob,n,&local.route))return 0;
    local.held=1;local.generation=generation;local.rotation=owner;
    local.period=period;local.saved=saved;local.duty=saved;
    *g=local;
    return 1;
}
static int node12(struct graph12 *g,u64 generation,u32 parent,u32 node,const struct route12 *r) {
    if(!g->held || g->stopping || generation!=g->generation || node>3 || node!=parent+1 ||
       g->nodes!=parent || !r || memcmp(&g->route,r,sizeof(*r)))return 0;
    g->nodes=node; /* encoder, connector, host owned by that connector's panel */
    return 1;
}
static u64 issue12(struct graph12 *g,u32 id,u32 brightness) {
    if(!g->held || g->stopping || g->pending || g->nodes!=3 || g->seq==~(u64)0)return 0;
    if(id) {
        if(g->index>=sizeof(order12) || order12[g->index]!=id || brightness)return 0;
        g->target=g->duty;
    } else {
        if(brightness>65535 || g->index!=5)return 0;
        u64 duty=((u64)brightness*g->period+32767)/65535;
        u64 minimum=((u64)g->route.minimum*g->period+127)/255;
        g->target=brightness && duty<minimum?(u32)minimum:(u32)duty;
    }
    g->pending=id+1;
    return ++g->seq;
}
static void stop12(struct graph12 *g) {
    if(!g->held || g->stopping)return;
    g->stopping=1;g->pending=0;
}
static int reply12(struct graph12 *g,u64 gen,u64 seq,u32 id,u32 pwm,u32 duty) {
    if(!seq || gen!=g->generation || seq!=g->seq || !g->held || g->stopping ||
       !g->pending || id>=12 || g->pending!=id+1)return 0;
    if(pwm!=g->route.hz_pwm || duty!=g->target){stop12(g);return 0;}
    g->duty=duty;
    g->pending=0;
    if(id){g->elapsed+=g->route.wait_us[id];g->index++;}
    return 1;
}
static int rewind12(struct graph12 *g,u64 generation,u32 node,int stopped,u32 duty) {
    if(!g->held || !g->stopping || g->generation!=generation || !stopped ||
       node!=g->nodes || duty!=g->saved)return 0;
    if(node){--g->nodes;return 1;}
    g->duty=duty;g->restored=1;g->held=0;
    return 1;
}
#endif
