/* Host-only, single thread. Unsupported DDI entry points abort on use. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern uint64_t marker;
extern int ordinary,failtask;
static size_t majors,stats,nodes,reports,warnings;
static size_t allocs,queues,ids,arenas;
static void *locks[128];
static size_t locked;
void *kmem_alloc(size_t size, int flags) {
    assert(size>0);
    uint64_t *a=calloc(1,size+16);
    assert(a);
    *a=size;
    ++allocs;
    memset(a+2,0xa5,size);
    return a+2;
}
void *kmem_zalloc(size_t size, int flags) { return memset(kmem_alloc(size,flags),0,size); }
void kmem_free(void *p,size_t size) {
    uint64_t *a=(uint64_t*)p-2;
    assert(allocs && *a==size);
    --allocs;
    *a=0;
    free(a);
}
static size_t held(void *p){
    for(size_t i=0;i<locked;i++) if(locks[i]==p) return i;
    return locked;
}
void mutex_init(void *p, const char *name,int type,void *arg){assert(p && held(p)==locked);}
void mutex_enter(void *p){assert(p && held(p)==locked && locked<128);locks[locked++]=p;}
void mutex_exit(void *p){size_t i=held(p);assert(i<locked);locks[i]=locks[--locked];}
void mutex_destroy(void *p){assert(p && held(p)==locked);}
void cv_init(void *p,const char *name,int type,void *arg){assert(p);}
void cv_destroy(void *p){assert(p);}
int servicing_interrupt(void){return 0;}
unsigned long ddi_get_kt_did(void){return 1;}
unsigned long ptob(unsigned long n){return n*4096;}
char *ddi_driver_name(void *dip){assert(dip==&marker);return ordinary ? "hostdrm" : "vgatext";}
int ddi_get_instance(void *dip){assert(dip==&marker);return 0;}
void *ddi_taskq_create(void *dip,const char *name,int threads,int pri,unsigned flags) {
    assert(threads==1 && !flags);
    if (ordinary) {
        assert(dip==&marker && (!strcmp(name,"gemfree") || !strcmp(name,"fencefree")));
    } else {
        assert(!dip && (!strcmp(name,"drm_private_gem") || !strcmp(name,"drm_private_fence")));
    }
    if(failtask) return NULL;
    ++queues;
    return kmem_alloc(16,0);
}
void *id_space_create(const char *n,int low,int high){
    assert(n && high>low && (ordinary ? !strncmp(n,"hostdrm",7) : !strncmp(n,"drm_private",11)));
    ++ids;
    return kmem_alloc(16,0);
}
void *vmem_create(const char *n,void *base,size_t size,size_t align,
    void *allocate,void *release,void *parent,size_t cache,int flags){
    assert(n && size && align && (ordinary ? !strncmp(n,"hostdrm",7) : !strncmp(n,"drm_private",11)));
    ++arenas;
    return kmem_alloc(16,0);
}
unsigned ddi_driver_major(void *dip) {
    assert(ordinary && dip==&marker);
    ++majors;
    return 17;
}
int ddi_create_minor_node(void *dip,const char *name,int type,unsigned minor,
    const char *node_type,int flags) {
    assert(ordinary && dip==&marker && !flags && nodes<2);
    assert(minor==(nodes ? 128 : 0));
    assert(!strcmp(name,nodes ? "renderD128" : "card0"));
    ++nodes;
    return 0;
}
void ddi_report_dev(void *dip){assert(ordinary && dip==&marker && !reports++);}
void *kstat_create(const char *module,int inst,const char *name,const char *class_,
    unsigned char type,unsigned n,unsigned char flags) {
    assert(ordinary && !strcmp(module,"hostdrm") && !inst && n);
    ++stats;
    return NULL; /* Ordinary registration permits unavailable statistics. */
}
void dev_err(void *dip,int level,const char *fmt,...){
    assert((ordinary || failtask) && dip==&marker && warnings<2);
    ++warnings;
}
void assert_held(void){
    if(failtask){
        assert(!locked && allocs && !queues && !ids && !arenas);
        assert(!nodes && !stats && !majors && !reports && warnings==1);
        return;
    }
    assert(nodes==(ordinary?2:0) && stats==nodes && warnings==stats);
    assert(majors==(ordinary?2:0) && reports==(ordinary?1:0));
    assert(!locked && allocs && queues==2 && ids==2 && arenas==1);
}
#define STOP(name) void name(void) { fputs("Unexpected DDI call " #name "\n",stderr); abort(); }
STOP(cmn_err)
STOP(ddi_remove_minor_node)
void *ddi_get_parent(void *dip){static uint64_t parent; assert(ordinary && dip==&marker); return &parent;}
STOP(ddi_intr_get_hilevel_pri)
STOP(ddi_dma_alloc_handle)
STOP(ddi_dma_addr_bind_handle)
STOP(ddi_dma_cookie_iter)
STOP(ddi_dma_free_handle)
STOP(ddi_dma_ncookies)
STOP(ddi_dma_unbind_handle)
STOP(ddi_taskq_destroy)
STOP(ddi_taskq_dispatch)
STOP(ddi_umem_alloc)
STOP(ddi_umem_free)
STOP(getminor)
STOP(id_space_destroy)
STOP(kstat_delete)
STOP(kstat_install)
STOP(kstat_named_init)
STOP(panic)
STOP(pollhead_clean)
STOP(rust_eh_personality)
STOP(vmem_destroy)
STOP(vmem_alloc)
STOP(vmem_free)
