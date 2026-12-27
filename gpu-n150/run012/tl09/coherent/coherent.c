/* Host-only test of the actual coherent cleanup path with RAM DDI calls. */
#include "lkpi_internal.h"
#include <lkpi_dma.c>
extern int show(const char *, ...) __asm__("printf");
extern void leave(int) __asm__("exit") __attribute__((noreturn));
#define CHECK(x) do { if (!(x)) { show("FAIL scenario=%d line=%u %s\n", fault, __LINE__, #x); leave(1); } } while (0)
enum { NORMAL, UNBIND, MEM, LATE_FAULT, VETO, CONSUMED_VETO, NOT_CLEARED };
static unsigned fault, unbinds, handles, memories, exits, puts_dev, frees, hwfaults;
static bool locked, indexed, permitted;
static struct pci_dev pci;
static struct lkpi_dma_coherent dc;
static unsigned char store[64];
const struct bus_type pci_bus_type = {0};

void (mutex_enter)(kmutex_t *m) { CHECK(m == &lkpi_dma_lock && !locked); locked = true; }
void (mutex_exit)(kmutex_t *m) { CHECK(m == &lkpi_dma_lock && locked); locked = false; }
void *avl_find(avl_tree_t *t, const void *k, avl_index_t *i)
{
    CHECK(locked && t == &lkpi_dma_coherents);
    return indexed && !lkpi_dma_coherent_cmp(k, &dc) ? &dc : NULL;
}
void avl_remove(avl_tree_t *t, void *p)
{
    CHECK(locked && t == &lkpi_dma_coherents && p == &dc && indexed);
    indexed = false;
}
int lkpi_pci_unbind_enter(struct pci_dev *d) { CHECK(locked && d == &pci); return 0; }
uint64_t lkpi_pci_unbind_generation(struct pci_dev *d) { CHECK(locked && d == &pci); return 23; }
bool lkpi_pci_io_closed(struct pci_dev *d) { CHECK(d == &pci); return true; }
bool lkpi_pci_unbind_ok(struct pci_dev *d) { CHECK(d == &pci); return permitted; }
void lkpi_pci_io_exit(struct pci_dev *d) { CHECK(!locked && d == &pci); exits++; }
void lkpi_pci_memory_fault(struct pci_dev *d) { CHECK(d == &pci); hwfaults++; permitted = false; }
void put_device(struct device *d) { CHECK(!locked && d == &pci.dev); puts_dev++; }
void kmem_free(void *p, size_t n) { CHECK(!locked && p == &dc && n == sizeof dc); frees++; }
void cmn_err(int level, const char *fmt, ...) { CHECK(level == CE_WARN); }

int ddi_dma_unbind_handle(ddi_dma_handle_t h)
{
    CHECK(!locked && h == (ddi_dma_handle_t)&dc && !unbinds++);
    return fault == UNBIND ? DDI_FAILURE : DDI_SUCCESS;
}
void ddi_dma_mem_free(ddi_acc_handle_t *hp)
{
    CHECK(!locked && *hp == (ddi_acc_handle_t)store && !memories++);
    if (fault != MEM)
        *hp = NULL;
}
static void release_handle(ddi_dma_handle_t *hp)
{
    CHECK(!locked && *hp == (ddi_dma_handle_t)&dc && !handles++ && unbinds == 1);
    if (fault == LATE_FAULT)
        permitted = false;
}
#ifdef LKPI_NPE_CHECKED_FREE
int i_ddi_npe_dma_free_checked(dev_info_t *dip, ddi_dma_handle_t *hp)
{
    CHECK(dip == pci.dev.lkpi_dip);
    release_handle(hp);
    if (fault == VETO)
        return DDI_FAILURE;
    if (fault != NOT_CLEARED)
        *hp = NULL;
    return fault == CONSUMED_VETO ? DDI_FAILURE : DDI_SUCCESS;
}
#else
void ddi_dma_free_handle(ddi_dma_handle_t *hp) { release_handle(hp); }
#endif

static int run(unsigned f)
{
    int ret;
    fault = f;
    unbinds = handles = memories = exits = puts_dev = frees = hwfaults = 0;
    permitted = indexed = lkpi_dma_ready = true;
    pci.dev.lkpi_dip = (dev_info_t *)&pci;
    pci.dev.bus = &pci_bus_type;
    pci.dev.lkpi_dma_attr.dma_attr_sgllen = 0;
    dc = (struct lkpi_dma_coherent){
        .dc_lease = { .dl_frozen = 23, .dl_phase = LKPI_DMA_ACTIVE, .dl_dev = &pci.dev },
        .dc_run = { .dr_bound = true, .dr_handle = (ddi_dma_handle_t)&dc },
        .dc_kva = (caddr_t)store, .dc_acc = (ddi_acc_handle_t)store,
        .dc_size = sizeof store, .dc_addr = 0x3000
    };
    INIT_LIST_HEAD(&lkpi_dma_leases);
    list_add(&dc.dc_lease.dl_link, &lkpi_dma_leases);
    CHECK(lkpi_dma_free_coherent_checked(&pci.dev, sizeof store, store, 0x4000) == -ENOENT);
    CHECK(indexed && !unbinds && !exits);
    ret = lkpi_dma_free_coherent_checked(&pci.dev, sizeof store, store, 0x3000);
    CHECK(!locked && !indexed && unbinds == 1 && exits == 1);
    CHECK(lkpi_dma_free_coherent_checked(&pci.dev, sizeof store, store, 0x3000) != 0);
    CHECK(unbinds == 1 && exits == 1);
    show("case %u rc %d unbind %u handle %u mem %u held %d put %u\n", f, ret, unbinds, handles, memories, lkpi_dma_busy(&pci.dev), puts_dev);
    if (fault == NORMAL) {
        CHECK(!ret && !hwfaults && handles == 1 && memories == 1);
        CHECK(!dc.dc_acc && !dc.dc_run.dr_handle && !lkpi_dma_busy(&pci.dev));
        CHECK(puts_dev == 1 && frees == 1);
        return 0;
    }
    CHECK(ret == -EIO && hwfaults && lkpi_dma_busy(&pci.dev));
    CHECK(!puts_dev && !frees && dc.dc_lease.dl_phase == LKPI_DMA_HELD);
    if ((fault != MEM && handles != (fault != UNBIND)) || memories != (fault == MEM) || !dc.dc_acc) {
        show("FAIL scenario=%u backing or handle order\n", fault);
        return 1;
    }
    return 0;
}
int main(void)
{
    int errors = 0;
    for (unsigned f = 0; f <=
#ifdef LKPI_NPE_CHECKED_FREE
        NOT_CLEARED
#else
        LATE_FAULT
#endif
        ; f++)
        errors += run(f);
    return errors != 0;
}
void lkpi_page_release(struct lx_page *p) { CHECK(false); }
dev_info_t *lkpi_dev_dip(const struct device *d) { CHECK(d == &pci.dev); return d->lkpi_dip; }
