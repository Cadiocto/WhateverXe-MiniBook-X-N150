#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <errno.h>
#include <assert.h>
typedef unsigned int uint_t;
typedef int dev_info_t;
typedef uint64_t pfn_t;
typedef struct { uint64_t dma_attr_addr_lo, dma_attr_addr_hi; } ddi_dma_attr_t;
typedef struct { uint64_t dmac_laddress; size_t dmac_size; } ddi_dma_cookie_t;
typedef ddi_dma_cookie_t *ddi_dma_handle_t;
#define PAGE_SHIFT 12
#define PAGE_SIZE 4096ul
#define P2ALIGN(a,b) ((a)&~((b)-1))
#define PFN_INVALID UINT64_MAX
#define WARN_ONCE(...) ((void)0)
#define DDI_DMA_MAPPED 1
#define DDI_SUCCESS 0
#define DDI_DMA_DONTWAIT 0
static pfn_t fixture_pfn;
static uint_t count, actual;
static int unbound, freed;
static ddi_dma_cookie_t cookies[3];
#define hat_getpfnum(h,x) (fixture_pfn)
static inline const ddi_dma_cookie_t *ddi_dma_cookie_iter(ddi_dma_handle_t h,const ddi_dma_cookie_t *p) {
    const ddi_dma_cookie_t *q=p?p+1:h;
    return q<h+actual?q:NULL;
}
#define ddi_dma_alloc_handle(dip,a,w,v,h) (*(h)=cookies,0)
#define ddi_dma_addr_bind_handle(h,a,k,l,f,d,x,c,n) (*(c)=cookies[0],*(n)=count,1)
#define ddi_dma_free_handle(h) ((void)(freed++,*(h)=NULL))
#define ddi_dma_unbind_handle(h) (++unbound)
