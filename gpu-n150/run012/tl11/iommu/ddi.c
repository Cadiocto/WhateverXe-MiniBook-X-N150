/* Host backend only. DDI never binds the allocations to root_devinfo.
 * Restrict all three non-contiguous RAM pages to the private tree. */
static struct dev_info root_node;
dev_info_t *root_devinfo = (void *)&root_node;
struct as kas;
static uint32_t backing[3072] __attribute__((aligned(4096)));
static int alloc_fault, handles, frees, memory;
int ddi_dma_alloc_handle(dev_info_t *d,const ddi_dma_attr_t *a,int (*f)(caddr_t),
    caddr_t arg,ddi_dma_handle_t *out)
{
    CHECK(!locks && !rw && !depth && d == (void*)&root_node && !f && !arg);
    CHECK(!handles && !*out && a->dma_attr_align == 4096 &&
        a->dma_attr_minxfer == 1 && a->dma_attr_sgllen >= 4 &&
        a->dma_attr_addr_hi == 0x3fffffffffffULL);
    if (alloc_fault == 1) return -1;
    *out = (void *)&handles;
    handles++;
    return 0;
}
int ddi_dma_mem_alloc(ddi_dma_handle_t h,size_t bytes,const ddi_device_acc_attr_t *a,
    uint_t flags,int (*f)(caddr_t),caddr_t arg,caddr_t *out,size_t *actual,
    ddi_acc_handle_t *m)
{
    CHECK(!locks && !rw && !depth && handles == 1 && h == (void*)&handles &&
        !f && !arg && !*m && !memory && flags == 16 && bytes == sizeof backing);
    if (alloc_fault == 2) return -1;
    *m = (void *)&memory;
    *out = (void*)backing;
    *actual = bytes - (alloc_fault == 3);
    __builtin_memset(backing,0x71,sizeof backing);
    memory++;
    return 0;
}
int i_ddi_npe_dma_free_checked(dev_info_t *d,ddi_dma_handle_t *h)
{
    CHECK(!locks && !rw && !depth && handles==1 && *h==(void*)&handles && d==root_devinfo);
    handles--;
    *h=0;
    return alloc_fault == 4 ? -1 : 0;
}
void ddi_dma_mem_free(ddi_acc_handle_t *m)
{
    CHECK(!locks && !rw && !depth && !handles && memory && *m==(void*)&memory);
    if (alloc_fault!=3) for (int i=0;i<3072;i++) CHECK(!backing[i]);
    if (alloc_fault==5) return;
    *m=0;
    memory--;
    frees++;
}
pfn_t hat_getpfnum(struct hat *h,caddr_t va)
{
    CHECK(!locks && !rw && !depth && memory && !handles && h==kas.a_hat);
    uintptr_t index=((uintptr_t)va-(uintptr_t)backing)/4096;
    CHECK(index<3 && !((uintptr_t)va & 4095));
    if (index == 2 && alloc_fault >= 6 && alloc_fault <= 11) {
        const pfn_t bad[] = {0, (pfn_t)-1, 1ULL<<34, 0x600, 0x300, 0x80100};
        return bad[alloc_fault-6];
    }
    if (alloc_fault == 100+(int)index) return 0x1000+index;
    return 0x600 + (index * 0x311);
}
