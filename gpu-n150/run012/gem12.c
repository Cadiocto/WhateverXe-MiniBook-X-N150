/* Single-threaded qualification adapter. Uses the pinned create and publish
 * handler from gem11. File, devmap and queue callbacks below are simulated.
 * No ioctl, process descriptor, device mapping or kernel entry. */
#define main control11
#include "gem11.c"
#undef main

typedef struct drm_i915_gem_object object;
struct channel {
    struct drm_file file;
    u64 generation, context, handles[2];
    unsigned descriptors, closing;
};
struct fd12 { struct channel *owner; u64 generation, id; unsigned slot; };
struct ticket { struct channel *owner; u64 generation, serial; };
struct view {
    struct ticket ticket;
    object *bo;
    unsigned revoked;
    u64 start,length;
};
struct batch {
    struct ticket ticket;
    u64 context;
    object *bo;
    unsigned render,idle,cancel,failed;
};
static u64 serial;
static struct drm_device device;
static struct ops bridge={init};
static struct intel_memory_region region={&device.gpu,4096,0,&bridge};

static int same(struct ticket a,struct ticket b) {
    return a.owner && a.owner==b.owner && a.serial==b.serial && a.generation==b.generation;
}
static int live(struct fd12 f) {
    return f.owner && f.slot<2 && f.id && f.owner->handles[f.slot]==f.id && f.owner->generation==f.generation && f.owner->descriptors && !f.owner->closing;
}
static struct fd12 open12(struct channel *c) {
    assert(!c->descriptors && !c->file.slot);
    *c=(struct channel){.generation=++serial,.descriptors=1};
    c->handles[0]=++serial;
    return (struct fd12){c,c->generation,serial,0};
}
static struct fd12 duplicate(struct fd12 fd) {
    assert(live(fd) && fd.owner->descriptors==1);
    fd.owner->descriptors++;
    fd.slot^=1;
    fd.id=fd.owner->handles[fd.slot]=++serial;
    return fd;
}
static int close12(struct fd12 *fd) {
    if (!live(*fd)) return -EBADF;
    struct channel *c=fd->owner;
    c->handles[fd->slot]=0;
    *fd=(struct fd12){0};
    if (!--c->descriptors) {
        c->context=0;
        c->closing=1;
        close_file(&c->file);
    }
    return 0;
}
static int create(struct fd12 fd,enum fault point) {
    if (!live(fd))return -EBADF;
    struct drm_i915_gem_create a={8191,0,0};
    fault=point;
    int rc=execute(&device,&fd.owner->file,0xc010645bU,&a);
    if (!rc)assert(a.handle==41 && a.size==8192);
    else assert(!a.handle && a.size==8191);
    return rc;
}
static int map12(struct fd12 fd,u32 handle,u64 start,u64 length,struct view *v,int failed) {
    if (!live(fd))return -EBADF;
    object *bo=fd.owner->file.slot;
    if (!bo || handle!=41 || !length || (start|length)%4096 ||
        start>bo->base.size || length>bo->base.size-start || v->bo)return -EINVAL;
    ++bo->refs;
    if (failed){i915_gem_object_put(bo);return -ENOMEM;}
    *v=(struct view){{fd.owner,fd.generation,++serial},bo,0,start,length};
    return 0;
}
static int access12(struct fd12 fd,const struct view *v) {
    return live(fd) && v->bo && !v->revoked && v->ticket.owner==fd.owner &&
           v->ticket.generation==fd.generation;
}
static int invalidate(struct view *v,struct ticket token,int ack) {
    if (!v->bo || !same(v->ticket,token))return -EINVAL;
    v->revoked=1;
    if (ack!=1)return -EBUSY; /* Retain storage until the invalidation completes. */
    i915_gem_object_put(v->bo);
    *v=(struct view){0};
    return 0;
}
static int submit(struct fd12 fd,const struct view *v,u64 context,struct batch *q,int inject) {
    if(!access12(fd,v) || !context || fd.owner->context!=context ||
       fd.owner->file.slot!=v->bo)return -EINVAL;
    if(q->bo)return -EBUSY;
    ++v->bo->refs;
    if(inject){i915_gem_object_put(v->bo);return -ENOMEM;}
    *q=(struct batch){.ticket={fd.owner,fd.generation,++serial},.context=context,.bo=v->bo};
    return 0;
}
enum event { RENDER,IDLE,FAIL,CANCEL,QUIESCED };
static int signal12(struct batch *q,struct ticket t,enum event e) {
    if(!q->bo || !same(q->ticket,t))return -EINVAL;
    if(e==CANCEL || e==FAIL) {
        if(q->cancel)return -EINVAL;
        q->cancel=1;
        q->failed=e==FAIL;
        return 0;
    }
    if(q->cancel) {
        if(e!=QUIESCED)return -EBUSY;
    } else {
        if(e==RENDER && !q->render)q->render=1;
        else if(e==IDLE && !q->idle)q->idle=1;
        else return -EINVAL;
        if(!q->render || !q->idle)return 0;
    }
    i915_gem_object_put(q->bo);
    *q=(struct batch){0};
    return 0;
}
#ifndef OI_SCANOUT12
static void qualify(int order) {
    struct channel a={0},b={0};
    struct fd12 first=open12(&a),alias=duplicate(first),peer=open12(&b);
    assert(create(first,COPYOUT)==-EFAULT && a.file.slot && a.file.slot->refs==1);
    struct fd12 bad=first;
    unsigned n=freed;
    assert(!close12(&first) && close12(&first)==-EBADF && freed==n && a.file.slot);
    assert(!live(bad) && create(bad,OK)==-EBADF && live(alias));
    assert(!close12(&alias) && freed==n+1 && !a.file.slot);
    assert(!create(peer,OK));
    first=open12(&a);
    assert(!create(first,OK) && b.file.slot!=a.file.slot);
    struct view v={0};
    assert(map12(first,42,0,4096,&v,0)==-EINVAL);
    assert(map12(first,41,4096,8192,&v,0)==-EINVAL);
    assert(map12(first,41,0,0,&v,0)==-EINVAL);
    assert(map12(first,41,UINT64_MAX-4095,8192,&v,0)==-EINVAL);
    assert(map12(first,41,1,4096,&v,0)==-EINVAL);
    assert(map12(first,41,4096,4096,&v,1)==-ENOMEM && a.file.slot->refs==1);
    assert(!map12(first,41,0,8192,&v,0) && a.file.slot->refs==2);
    struct ticket map=v.ticket;
    assert(!access12(peer,&v));
    a.context=++serial;
    b.context=++serial;
    struct batch q={0};
    assert(submit(peer,&v,b.context,&q,0)==-EINVAL);
    assert(submit(first,&v,b.context,&q,0)==-EINVAL);
    assert(submit(first,&v,a.context,&q,1)==-ENOMEM && a.file.slot->refs==2);
    assert(!submit(first,&v,a.context,&q,0) && q.bo->refs==3);
    assert(submit(first,&v,a.context,&q,0)==-EBUSY);
    struct ticket job=q.ticket;
    assert(signal12(&q,map,RENDER)==-EINVAL && invalidate(&v,job,1)==-EINVAL);
    assert(invalidate(&v,map,0)==-EBUSY && !access12(first,&v) && q.bo->refs==3);
    struct fd12 stale=first;
    assert(!close12(&first) && q.bo->refs==2);
    first=open12(&a);
    assert(!live(stale) && create(stale,OK)==-EBADF && !access12(first,&v));
    assert(!create(first,OK) && a.file.slot!=q.bo);
    n=freed;
    if(order&1)assert(!invalidate(&v,map,1) && q.bo->refs==1);
    assert(signal12(&q,job,QUIESCED)==-EINVAL);
    enum event e=(order&2)?IDLE:RENDER;
    if(order&4) {
        assert(!signal12(&q,job,(order&8)?FAIL:CANCEL));
        assert(signal12(&q,job,e)==-EBUSY && signal12(&q,job,CANCEL)==-EINVAL);
        assert(!signal12(&q,job,QUIESCED));
    } else {
        assert(!signal12(&q,job,e) && signal12(&q,job,e)==-EINVAL);
        assert(freed==n && !signal12(&q,job,e==IDLE?RENDER:IDLE));
    }
    if(!(order&1))assert(freed==n && v.bo->refs==1 && !invalidate(&v,map,1));
    assert(freed==n+1 && invalidate(&v,map,1)==-EINVAL && signal12(&q,job,e)==-EINVAL);
    assert(!map12(first,41,0,4096,&v,0));
    a.context=++serial;
    assert(!submit(first,&v,a.context,&q,0));
    assert(signal12(&q,job,e)==-EINVAL && invalidate(&v,map,1)==-EINVAL);
    assert(!signal12(&q,q.ticket,IDLE) && !signal12(&q,q.ticket,RENDER));
    assert(!invalidate(&v,v.ticket,1));
    assert(!close12(&first) && !close12(&peer) && freed==allocs);
}
int main(void) {
    assert(control11()==0);
    unsigned start=allocs;
    device.gpu.mm.regions[0]=&region;
    for(int i=0;i<16;i++)qualify(i);
    printf("RUN012 GEM alias-copyout=16 fault-and-retirement-orders=16 alloc=%u free=%u stale-epoch=refused PASS\n",
           allocs-start,freed-start);
    return 0;
}
#endif
