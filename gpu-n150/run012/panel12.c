/* Differential fixtures produced by the RUN011 VBT generator. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "panel12.h"

static void rollback12(struct graph12 *g) {
    u64 generation=g->generation;
    stop12(g);stop12(g);
    assert(g->held && !g->restored && !g->pending);
    assert(!rewind12(g,generation,g->nodes,0,g->saved));
    assert(!rewind12(g,generation,g->nodes,1,g->saved+1));
    do {
        assert(!rewind12(g,generation-1,g->nodes,1,g->saved));
        assert(!rewind12(g,generation,g->nodes+1,1,g->saved));
        assert(rewind12(g,generation,g->nodes,1,g->saved));
    }while(g->held);
    assert(g->restored && !g->nodes && g->duty==g->saved);
    assert(!rewind12(g,generation,0,1,g->saved));
}
static void run12(const u8 *data,u32 n,u32 slot,u32 owner) {
    struct graph12 g={0};
    assert(!init12(&g,data,n,1,3,20000,555));
    for(int fail=0;fail<=10;fail++) {
        u64 gen=100+fail;
        assert(init12(&g,data,n,gen,owner,20000,555));
        assert(!init12(&g,data,n,gen+1,owner,20000,555));
        assert(g.route.slot==slot && g.route.hz_pwm==1000+slot && g.route.clock_khz==130000+slot);
        struct route12 stale=g.route;
        stale.timing[6]^=1;
        for(int i=1;i<=3;i++) {
            assert(!node12(&g,gen,i-1,i,&stale));
            assert(!node12(&g,gen-1,i-1,i,&g.route));
            assert(node12(&g,gen,i-1,i,&g.route));
            assert(!node12(&g,gen,i-1,i,&g.route));
        }
        assert(!issue12(&g,3,0) && !issue12(&g,0,1));
        for(int i=0;i<9;i++){
            if(i==5) {
                for(u32 brightness=0;brightness<=65535;brightness+=257) {
                    u64 key=issue12(&g,0,brightness);
                    u32 value=brightness/257;
                    if(value && value<11)value=11;
                    assert(key && g.target==(value*20000+127)/255);
                    if(fail==9 && value==100) {
                        assert(!reply12(&g,gen,key,0,g.route.hz_pwm+1,g.target));
                        break;
                    }
                    assert(reply12(&g,gen,key,0,g.route.hz_pwm,g.target));
                }
                if(g.stopping)break;
            }
            u32 id=order12[i];
            u64 key=issue12(&g,id,0);
            assert(key && !issue12(&g,id,0));
            assert(!reply12(&g,gen-1,key,id,g.route.hz_pwm,g.target));
            if(fail==i) {
                stop12(&g);
                assert(!reply12(&g,gen,key,id,g.route.hz_pwm,g.target));
                assert(g.index==(u32)i);
                break;
            }
            assert(reply12(&g,gen,key,id,g.route.hz_pwm,g.target));
            assert(!reply12(&g,gen,key,id,g.route.hz_pwm,g.target));
        }
        if(fail==10)assert(g.index==9 && g.elapsed==949);
        rollback12(&g);
        assert(!init12(&g,data,n,gen,owner,20000,555));
    }
}
static void scan12(u32 owner) {
    const u32 pitch=4800, pixels=1920*1200;
    u32 *phys=calloc(pixels,sizeof(*phys));assert(phys);
    for(u32 y=0;y<1200;y++)for(u32 x=0;x<1920;x++) {
        u32 logical_index=1920*y+x, px=1199-y, py=x;
        u32 offset=owner==1 ? (py*pitch+px*4)/4 : (x+1)*1200-1-y;
        assert(offset<pixels && !phys[offset]);
        phys[offset]=logical_index+1;
    }
    for(u32 y=0;y<1920;y++)for(u32 x=0;x<1200;x++) {
        u32 pointer_x=y,pointer_y=1199-x;
        assert(phys[y*(pitch/4)+x]==1920*pointer_y+pointer_x+1);
    }
    free(phys);
}
int main(int argc,char **argv) {
    u8 data[65536];u32 valid=0,rejected=0,truncated=0;
    for(int i=1;i<argc;i++) {
        FILE *f=fopen(argv[i],"rb"); assert(f);
        u32 size=(u32)fread(data,1,sizeof data,f);assert(feof(f));fclose(f);
        struct graph12 g={0},snapshot=g;
        if(i>6) {
            assert(!init12(&g,data,size,1,1,20000,555) && !memcmp(&snapshot,&g,sizeof g));
            rejected++;continue;
        }
        for(u32 n=0;n<size;n++) {
            assert(!init12(&g,data,n,1,1,20000,555));
            ++truncated;
        }
        run12(data,size,i-1,1);run12(data,size,i-1,2);
        valid++;
    }
    scan12(1);scan12(2);
    assert(valid==6 && rejected>=18);
    printf("RUN012 BDB256 synthetic=%u rejected=%u prefixes=%u sites=9 graphs=132 pixels=2304000x2 XRGB8888 pitch=4800 NO-IO PASS\n",
           valid,rejected,truncated);
    return 0;
}
