/* Isolated integration of the GEM adapter, flip queue and synthetic panel.
 * No registers, ioctls, device callbacks or worker threads. */
#ifdef NDEBUG
#error Assertions required in this offline harness
#endif
#define OI_SCANOUT12
#include "gem12.c"
#include "panel12.h"

#define FRAME_BYTES (UINT64_C(4800)*1920)
struct plane12 {
    struct batch job;
    u64 generation;
    unsigned front;
};
struct output12 {
    struct graph12 panel;
    struct plane12 *front, *pending, *retained;
    u64 msc, stop_serial;
    int quiescent;
};

static int queue12(struct output12 *s, struct plane12 *p, struct fd12 fd,
                   struct view *v, u64 gen, unsigned owner, u32 pitch, u64 offset) {
    struct graph12 *g=&s->panel;
    if (!g->held || g->stopping || g->index!=5 || g->pending || g->generation!=gen ||
        g->nodes!=3 || g->rotation!=owner || !access12(fd,v) || pitch!=4800 ||
        offset!=0 || v->start || v->length!=FRAME_BYTES || v->bo->base.size!=FRAME_BYTES) return -EINVAL;
    if (s->pending || s->retained || p->job.bo || p->front ||
        (s->front && s->front->job.bo==v->bo)) return -EBUSY;
    int rc=submit(fd,v,fd.owner->context,&p->job,0);
    if (rc) return rc;
    p->generation=gen;
    s->pending=p;
    return 0;
}

/* Exactly one display reference via the existing batch. A render signal
 * alone never retires the BO. The old front needs an independent idle. */
static int latch12(struct output12 *s, u64 gen, u64 msc, struct ticket token) {
    struct plane12 *p=s->pending;
    if (!p || gen!=s->panel.generation || p->generation!=gen || !same(token,p->job.ticket) ||
        !p->job.render || p->job.cancel || s->panel.stopping || s->retained ||
        msc<=s->msc) return -EINVAL;
    if (s->front) {
        s->retained=s->front;
        s->retained->front=0;
    }
    s->front=p;
    p->front=1;
    s->pending=NULL;
    s->msc=msc;
    return 0;
}
static int retire12(struct output12 *s, u64 gen, struct ticket t) {
    struct plane12 *p=s->retained;
    if (!p || p->front || p->generation!=gen || !same(p->job.ticket,t)) return -EINVAL;
    int rc=signal12(&p->job,t,IDLE);
    if (!rc) s->retained=NULL;
    return rc;
}
static u64 halt12(struct output12 *s) {
    if (!s->panel.held || s->stop_serial) return 0;
    stop12(&s->panel);
    if (s->pending && !s->pending->job.cancel)
        if (signal12(&s->pending->job,s->pending->job.ticket,CANCEL)) return 0;
    return s->stop_serial=++serial;
}
static int quiet12(struct output12 *s, u64 gen, u64 key, int engine, int display) {
    if (!s->panel.stopping || s->panel.generation!=gen || !key || key!=s->stop_serial ||
        s->quiescent || engine!=1 || display!=1 || s->retained) return -EBUSY;
    if (s->pending) {
        struct batch *q=&s->pending->job;
        int rc=signal12(q,q->ticket,QUIESCED);
        if (rc) return rc;
        s->pending=NULL;
    }
    if (s->front) {
        s->retained=s->front;
        s->front->front=0;
        s->front=NULL;
    }
    s->quiescent=1;
    return 0;
}
static int recover12(struct output12 *s,u64 gen,u64 key,u32 duty) {
    if (!s->quiescent || s->pending || s->front || s->retained || key!=s->stop_serial ||
        gen!=s->panel.generation || duty!=s->panel.saved || !s->panel.held) return -EBUSY;
    do {
        if (!rewind12(&s->panel,gen,s->panel.nodes,1,duty)) return -EINVAL;
    } while (s->panel.held);
    return 0;
}

static struct fd12 frame12(struct channel *c, struct view *v) {
    struct fd12 first=open12(c),fd=duplicate(first);
    struct drm_i915_gem_create a={FRAME_BYTES,0,0};
    fault=OK;
    assert(!execute(&device,&c->file,0xc010645bU,&a));
    assert(!close12(&first) && live(fd));
    assert(create(first,OK)==-EBADF);
    assert(a.handle==41 && a.size==FRAME_BYTES);
    assert(!map12(fd,41,0,FRAME_BYTES,v,0));
    c->context=++serial;
    return fd;
}
static void integration(const u8 *blob,u32 length,unsigned rotation,unsigned how) {
    struct output12 out={0};
    struct graph12 *g=&out.panel;
    u64 gen=++serial;
    assert(init12(g,blob,length,gen,rotation,20000,555));
    for (unsigned i=1;i<=3;i++) assert(node12(g,gen,i-1,i,&g->route));
    for (unsigned i=0;i<5;i++) {
        unsigned n=order12[i];
        u64 seq=issue12(g,n,0);
        assert(seq && reply12(g,gen,seq,n,g->route.hz_pwm,g->target));
    }
    struct plane12 a={0},b={0};
    struct channel ca={0},cb={0};
    struct view va={0},vb={0};
    struct fd12 fa=frame12(&ca,&va),fb=frame12(&cb,&vb);
    assert(queue12(&out,&a,fa,&va,gen,3,4800,0)==-EINVAL);
    assert(queue12(&out,&a,fa,&va,gen,rotation,4799,0)==-EINVAL);
    assert(queue12(&out,&a,fa,&va,gen,rotation,4800,UINT64_MAX)==-EINVAL);
    assert(queue12(&out,&a,fb,&va,gen,rotation,4800,0)==-EINVAL);
    struct view fragment={0};
    assert(!map12(fa,41,4096,4096,&fragment,0));
    assert(queue12(&out,&a,fa,&fragment,gen,rotation,4800,0)==-EINVAL);
    assert(!invalidate(&fragment,fragment.ticket,1));
    assert(!queue12(&out,&a,fa,&va,gen,rotation,4800,0));
    struct ticket first=a.job.ticket;
    assert(latch12(&out,gen,1,first)==-EINVAL && !out.front);
    assert(!signal12(&a.job,first,RENDER));
    assert(!latch12(&out,gen,1,first) && out.front==&a);
    assert(retire12(&out,gen,first)==-EINVAL);
    assert(queue12(&out,&b,fa,&va,gen,rotation,4800,0)==-EBUSY);
    assert(!queue12(&out,&b,fb,&vb,gen,rotation,4800,0));
    struct ticket next=b.job.ticket;
    assert(!close12(&fa) && !close12(&fb));
    assert(!invalidate(&va,va.ticket,1));
    assert(invalidate(&vb,vb.ticket,0)==-EBUSY && invalidate(&vb,vb.ticket,-1)==-EBUSY);
    unsigned start=freed;
    if (how==1) assert(!signal12(&b.job,next,FAIL));
    if (how>=2) {
        assert(!signal12(&b.job,next,RENDER));
        assert(latch12(&out,gen,1,next)==-EINVAL && latch12(&out,gen-1,2,next)==-EINVAL);
        assert(latch12(&out,gen,2,first)==-EINVAL && out.front==&a);
    }
    if (how==3) assert(!latch12(&out,gen,2,next) && out.front==&b);
    u64 bright=issue12(g,0,1000);
    assert(bright);
    u64 stop=halt12(&out);
    assert(stop && !halt12(&out) && !reply12(g,gen,bright,0,g->route.hz_pwm,g->target));
    assert(latch12(&out,gen,3,next)==-EINVAL);
    assert(quiet12(&out,gen,stop,0,1)==-EBUSY && quiet12(&out,gen,stop,1,0)==-EBUSY);
    assert(quiet12(&out,gen-1,stop,1,1)==-EBUSY && quiet12(&out,gen,stop-1,1,1)==-EBUSY);
    assert(freed==start && recover12(&out,gen,stop,555)==-EBUSY);
    if (how==3) {
        assert(quiet12(&out,gen,stop,1,1)==-EBUSY);
        assert(retire12(&out,gen,next)==-EINVAL && !retire12(&out,gen,first));
    }
    assert(!quiet12(&out,gen,stop,1,1));
    assert(recover12(&out,gen,stop,555)==-EBUSY);
    assert(!retire12(&out,gen,how==3?next:first));
    assert(freed==start+1 && vb.bo->refs==1);
    assert(!invalidate(&vb,vb.ticket,1) && freed==start+2);
    assert(recover12(&out,gen,stop,554)==-EBUSY);
    assert(!recover12(&out,gen,stop,555) && g->restored && !g->held);
    assert(recover12(&out,gen,stop,555)==-EBUSY && allocs==freed);
}
int main(void) {
    device.gpu.mm.regions[0]=&region;
    for (int i=0;i<6;i++) {
        u8 blob[65536];
        unsigned n=0;
        for (;;) {
            int value;
            assert(scanf("%d",&value)==1);
            if (value==-1)break;
            assert(value>=0 && value<256 && n<sizeof(blob));
            blob[n++]=value;
        }
        for(unsigned owner=1;owner<=2;owner++)
            for(unsigned how=0;how<4;how++) integration(blob,n,owner,how);
    }
    assert(allocs==96 && freed==96);
    puts("KMS/GEM synthetic: 6 slots x 2 rotations x 4 retirement paths, 96 BOs released. NO IO.");
    return 0;
}
