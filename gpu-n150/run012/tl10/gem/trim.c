// SPDX-License-Identifier: MIT
// This fixture covers a prefix unmap of a non-remappable devmem handle.
// Stop if the gate body enters a different branch than the one under test.
#define NULL ((void *)0)
#define ASSERT(x) do { if (!(x)) __builtin_trap(); } while (0)
#define PAGEOFFSET 4095
#define btop(n) ((n)>>12)
#define ptob(n) ((n)<<12)
#define HOLD_DHP_LOCK(h) ASSERT(!((h)->dh_flags & DEVMAP_ALLOW_REMAP))
#define RELE_DHP_LOCK(h) HOLD_DHP_LOCK(h)
#define cookie_is_pmem(c) (__builtin_trap(), 0)
static devmap_handle_t *devmap_handle_unmap(devmap_handle_t *h) {
    (void)h;
    __builtin_trap();
}
#include "head.c"
unsigned fixture_type(unsigned i) {
    const unsigned kinds[] = {DEVMAP_ACCESS, DEVMAP_PROT, DEVMAP_LOCK, DEVMAP_UNLOCK};
    ASSERT(i < 4);
    return kinds[i];
}
void *fixture_trim(void (*cb)(devmap_cookie_t,void *,offset_t,size_t,
    devmap_cookie_t,void **,devmap_cookie_t,void **))
{
    devmap_handle_t *h = &handles[0];
    ASSERT(!writer && !h->dh_flags && h->dh_len == 12288 && h->dh_uoff == 4096);
    h->dh_callbackops.devmap_unmap = cb;
    h->dh_cookie = DEVMAP_DEVMEM_COOKIE;
    writer = 1;
    devmap_handle_unmap_head(h,4096);
    writer = 0;
    ASSERT(h->dh_pvtp && h->dh_uoff == 8192 && h->dh_len == 8192 &&
        h->dh_uvaddr == (void *)0x12000 && h->dh_roff == 4096 && h->dh_pfn == 1);
    return h->dh_pvtp;
}
