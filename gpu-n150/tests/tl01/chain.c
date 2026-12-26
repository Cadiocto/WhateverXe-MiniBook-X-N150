/* SPDX-License-Identifier: MIT */
#define WITH_CHAIN
#include "scan.c"
#include "scratch.c"

static unsigned mode, lookups;
static struct bo_snapshot frames[3];
static struct bo_observation trace[3];
static struct scan_plan s;

static int
translate(void *arg,uint64_t d,uint64_t e,uint64_t dma,uint64_t *pa)
{
    if (dma>=0x10000000) return resolve(arg,d,e,dma,pa);
    assert(held==6 && !valid(arg,d,e) && scan_drop(&s)<0);
    lookups++;
    *pa=dma+(dma>=0x10000?(1ULL<<41):((1ULL<<40)-4096));
    if (mode==4 && lookups==72) epoch++;
    if (mode==5 && dma==0x1f000 && lookups==45) (*pa)+=4096;
    if (mode==6 && lookups==1) return -1;
    return 0;
}

static void
run(unsigned n)
{
    struct bo_path p;
    struct scan_input in=sample();
    mode=n;lookups=0;epoch=5;reads=ggc=0;
    in.resolve=translate;
    fixture(&p,&trace[0],65536,n);
    p.domain=2;p.epoch=5;
    p.protected_pa=0xc0000000;p.protected_end=0xc2000000;
    for (unsigned i=0;i<9;i++) {
        struct proof_page *a=i<5?p.pages+i:p.scratch+(i-5);
        a->domain=p.domain;a->epoch=p.epoch;
    }
    for (unsigned i=0;i<3;i++) {
        trace[i]=trace[0];
        trace[i].domain=2;trace[i].epoch=5;
        trace[i].time_ns+=i;trace[i].cpu_sync_generation+=i;
        frames[i]=image;trace[i].image=&frames[i];
    }
    trace[2].page[p.word]=p.expected;trace[2].fence_status=1;
    trace[2].completed_irq_seqno=p.seqno;trace[2].interrupt_counter++;
    assert(!scan_prepare(&s,&in) && scan_check_bo(&s,&p,trace,100)<0);
    assert(!scan_verify(&s,saved) && held==6 && reads==2250);
    switch(n) {
    case 1:p.epoch++;break;
    case 2:p.protected_end-=4096;break;
    case 3:p.limit*=2;break;
    case 7:p.pages[4].cpu=s.bar[1].start;break;
    case 8:p.scratch[3].cpu=s.bar[0].start;break;
    case 9:p.pages[4].cpu=p.protected_end-4096;break;
    case 10:frames[2].bytes[65535]=1;break;
    case 11:trace[1].page[0]=1;break;
    case 12:p.has_scratch=0;break;
    case 13:trace[2].completed_irq_seqno--;break;
    case 14:frames[1].table[0][0]=0;break;
    case 15:epoch++;break;
    }
    int rc=scan_check_bo(&s,&p,trace,100);
    if ((rc==0)!=(n==0)) fprintf(stderr,"chain n=%u rc=%d lookup=%u hel=%u\n",n,rc,lookups,held);
    assert((rc==0)==(n==0));
    if (n==0 || n==4)assert(lookups==72);
    if (n==5)assert(lookups==45);
    assert(held==6 && scan_check_bo(&s,&p,trace,100)<0);
    assert(!scan_drop(&s) && !held);
}

int main(void)
{
    for (unsigned n=0;n<16;n++)run(n);
    puts("PASS 16 joined GGTT/PPGTT snapshots, 2250 scanout pages, 3 x 24 translations, no retry");
}
