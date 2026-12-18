/* Compile-only against the sealed OpenIndiana SDK. No calls, no entry point. */
#include <sys/types.h>
#include <sys/conf.h>
#include <sys/ddi.h>
#include <sys/sunddi.h>

typedef int (*callback_t6)(caddr_t);
#define CHECK_API(name, type) _Static_assert( \
    __builtin_types_compatible_p(__typeof__(&(name)), type), #name)
CHECK_API(ddi_dma_alloc_handle, int (*)(dev_info_t *, const ddi_dma_attr_t *,
    callback_t6, caddr_t, ddi_dma_handle_t *));
CHECK_API(ddi_dma_free_handle, void (*)(ddi_dma_handle_t *));
CHECK_API(ddi_dma_mem_alloc, int (*)(ddi_dma_handle_t, size_t,
    const ddi_device_acc_attr_t *, uint_t, callback_t6, caddr_t, caddr_t *,
    size_t *, ddi_acc_handle_t *));
CHECK_API(ddi_dma_mem_free, void (*)(ddi_acc_handle_t *));
CHECK_API(ddi_dma_addr_bind_handle, int (*)(ddi_dma_handle_t, struct as *,
    caddr_t, size_t, uint_t, callback_t6, caddr_t, ddi_dma_cookie_t *, uint_t *));
CHECK_API(ddi_dma_cookie_get, const ddi_dma_cookie_t *(*)(ddi_dma_handle_t,uint_t));
CHECK_API(ddi_dma_cookie_iter, const ddi_dma_cookie_t *(*)(ddi_dma_handle_t,
    const ddi_dma_cookie_t *));
CHECK_API(ddi_dma_sync, int (*)(ddi_dma_handle_t, off_t, size_t, uint_t));
CHECK_API(ddi_dma_unbind_handle, int (*)(ddi_dma_handle_t));
_Static_assert(sizeof (((ddi_dma_cookie_t *)0)->dmac_laddress)==8, "cookie address");
_Static_assert(sizeof (((ddi_dma_cookie_t *)0)->dmac_size)==8, "cookie size");
_Static_assert(DDI_DMA_MAPPED!=DDI_DMA_PARTIAL_MAP, "partial mapping distinct");
#ifdef RUN006_NEGATIVE
CHECK_API(ddi_dma_unbind_handle, void (*)(ddi_dma_handle_t));
#endif
