/* Test executable only. Real LinuxKPI PCI and DMA with in-memory DDI. */
#include "lkpi_internal.h"
static kthread_t *test_thread = (kthread_t *)1;
#undef curthread
#define curthread test_thread
#include <lkpi_pci.c>
#include <lkpi_dma.c>
#include "cases.h"

extern int host_printf(const char *, ...) __asm__("printf");
extern void host_exit(int) __asm__("exit") __attribute__((noreturn));
#define CHECK(x) do { if (!(x)) { host_printf("PCI case %d, line %u: %s\n", test, __LINE__, #x); host_exit(1); } } while (0)
extern bool check_submission(struct pci_dev *);
extern bool check_retention(struct pci_dev *, bool, int);
static enum scenario test;
static struct lkpi_pdev lp;
static struct lkpi_pci_grant grant;
static struct lkpi_dma_lease scratch, buffer, other;
static struct device foreign;
static unsigned writes, reads, holds, sleeps;
static u16 command;
static bool fail_access;

void lkpi_device_fini(struct device *d) { CHECK(false); }
void kmem_free(void *p, size_t n) { CHECK(false); }
void (mutex_destroy)(kmutex_t *m) { CHECK(false); }
void pci_config_teardown(ddi_acc_handle_t *h) { CHECK(false); }
void lkpi_dev_printk(const char *lv, const struct device *d, const char *fmt, ...)
{
    CHECK(d == &lp.lp_pdev.dev);
}
void delay(clock_t ticks) { CHECK(ticks == 1 && ++sleeps <= 32); }
bool lkpi_io_pending(void *owner, unsigned n) { CHECK(owner == &lp && !n); return false; }
struct dev_ops *mod_hold_dev_by_devi(dev_info_t *dip)
{
    CHECK(dip == grant.dip && !holds++);
    return (struct dev_ops *)&lp;
}
int ddi_check_acc_handle(ddi_acc_handle_t h)
{
    CHECK(h == lp.lp_pdev.lkpi_cfg);
    return fail_access ? DDI_FAILURE : DDI_SUCCESS;
}
void ddi_fm_acc_err_get(ddi_acc_handle_t h, ddi_fm_error_t *e, int version)
{
    CHECK(h == lp.lp_pdev.lkpi_cfg);
    e->fme_status = DDI_FM_OK;
}
uint8_t pci_config_get8(ddi_acc_handle_t h, off_t o) { CHECK(false); }
uint32_t pci_config_get32(ddi_acc_handle_t h, off_t o) { CHECK(false); }
void pci_config_put8(ddi_acc_handle_t h, off_t o, uint8_t v) { CHECK(false); }
void pci_config_put32(ddi_acc_handle_t h, off_t o, uint32_t v) { CHECK(false); }
uint16_t pci_config_get16(ddi_acc_handle_t h, off_t o)
{
    CHECK(h == lp.lp_pdev.lkpi_cfg && o == PCI_COMMAND);
    reads++;
    return command;
}
void pci_config_put16(ddi_acc_handle_t h, off_t o, uint16_t v)
{
    CHECK(h == lp.lp_pdev.lkpi_cfg && o == PCI_COMMAND && writes < 2);
    CHECK(v == (writes ? PCI_COMMAND_MEMORY : PCI_COMMAND_MEMORY | PCI_COMMAND_MASTER));
    writes++;
    command = v;
}

static void bind_fixture(struct lkpi_dma_lease *l, struct device *d)
{
    *l = (struct lkpi_dma_lease){ .dl_dev = d, .dl_phase = LKPI_DMA_ACTIVE };
    list_add_tail(&l->dl_link, &lkpi_dma_leases);
}

const void *setup_pci(dev_info_t *dip, int scenario)
{
    struct pci_dev *d = &lp.lp_pdev;

    test = scenario;
    writes = reads = holds = sleeps = 0;
    fail_access = false;
    command = PCI_COMMAND_MEMORY;
    grant = (struct lkpi_pci_grant){ .dip = dip, .command = command, .generation = 23 };
    lp = (struct lkpi_pdev){ .lp_grant = test == NO_GRANT ? NULL : &grant,
        .lp_cmd_thread = curthread, .lp_busy_thread = curthread,
        .lp_fm_initialized = true, .lp_cfg_fma = true };
    d->dev.lkpi_dip = dip;
    d->dev.release = lkpi_pci_dev_release;
    d->dev.bus = &pci_bus_type;
    d->lkpi_cfg = (ddi_acc_handle_t)&lp;
    d->cfg_size = 256;
    lkpi_dma_ready = true;
    INIT_LIST_HEAD(&lkpi_dma_leases);
    return &grant;
}

static bool begin_unbind(struct lkpi_dma_lease *l)
{
    mutex_enter(&lkpi_dma_lock);
    bool ok = lkpi_dma_release_begin(l);
    mutex_exit(&lkpi_dma_lock);
    if (ok)
        lkpi_dma_exit(l->dl_dev);
    return ok;
}

void check_frozen(void)
{
    CHECK(scratch.dl_frozen == 23 && buffer.dl_frozen == 23 && !other.dl_frozen);
    CHECK(scratch.dl_phase == LKPI_DMA_ACTIVE && buffer.dl_phase == LKPI_DMA_ACTIVE);
    CHECK(!check_submission(&lp.lp_pdev) && !begin_unbind(&scratch));
    CHECK(writes == 1 && lkpi_io_read(&lp) == (LKPI_IO_READY | LKPI_IO_STOP));
}

void exercise_pci(void)
{
    struct pci_dev *d = &lp.lp_pdev;
    int err = lkpi_pci_probe_permitted(d);

    if (test == NO_GRANT || test == UNITY || test == NO_NEXUS) {
        CHECK(err < 0 && !holds && !reads && !writes && !check_submission(d));
        CHECK(lkpi_pci_busmaster_claim(d) < 0 && !reads && !writes);
        return;
    }
    CHECK(!err && holds == 1 && !writes && !check_submission(d));
    CHECK(!lkpi_pci_busmaster_claim(d) && writes == 1 && check_submission(d));
    bind_fixture(&scratch, &d->dev);
    bind_fixture(&other, &foreign);
    bind_fixture(&buffer, &d->dev);
    if (test == HELD) buffer.dl_phase = LKPI_DMA_HELD;
    if (test == STALLED_BIND) buffer.dl_phase = LKPI_DMA_SETUP;
    if (test == ACTIVE || test == LIVE) {
        CHECK(check_retention(d, test == LIVE, test == LIVE ? 0 : -EIO));
        CHECK(!check_submission(d) && !lkpi_pci_unbind_ok(d));
        CHECK(!begin_unbind(&scratch) && !begin_unbind(&buffer));
        CHECK(!scratch.dl_frozen && !buffer.dl_frozen && !other.dl_frozen);
        CHECK(lp.lp_driver_held && writes == 1 && (command & PCI_COMMAND_MASTER));
        CHECK(lkpi_pci_busmaster_quarantined(d));
        return;
    }
    err = lkpi_pci_stop_begin(d);
    CHECK(!other.dl_frozen && !check_submission(d));
    if (test == HELD || test == STALLED_BIND) {
        CHECK(err == (test == HELD ? -EIO : -ETIMEDOUT));
        CHECK(sleeps == (test == HELD ? 0 : 32));
        CHECK(!scratch.dl_frozen && !buffer.dl_frozen);
    } else if (test >= NO_IDLE && test <= OLD_DRAIN) {
        CHECK(err < 0 && scratch.dl_frozen == 23 && buffer.dl_frozen == 23);
    } else {
        CHECK(!err);
        check_frozen();
    }
    fail_access = test == FMA;
    err = lkpi_pci_busmaster_release(d, true);
    if (test != CLEAN && test != STALE_LEASE && test != FOREIGN_LEASE) {
        CHECK(err < 0 && writes == 1 && (command & PCI_COMMAND_MASTER));
        CHECK(lkpi_pci_busmaster_quarantined(d) && !lkpi_pci_unbind_generation(d));
        CHECK(!begin_unbind(&scratch) && !check_submission(d));
        CHECK(lkpi_pci_busmaster_release(d, true) < 0 && writes == 1);
        CHECK(lp.lp_driver_held && scratch.dl_phase == LKPI_DMA_ACTIVE);
        return;
    }
    CHECK(!err && writes == 2 && command == PCI_COMMAND_MEMORY);
    CHECK(lkpi_pci_unbind_generation(d) == 23 && !check_submission(d));
    CHECK(!lkpi_pci_busmaster_release(d, true) && writes == 2);
    if (test == STALE_LEASE || test == FOREIGN_LEASE) {
        buffer.dl_frozen = test == STALE_LEASE ? 22 : 0;
        CHECK(!begin_unbind(&buffer) && !begin_unbind(&scratch));
        CHECK(lkpi_pci_busmaster_quarantined(d) && !lkpi_pci_unbind_generation(d));
    } else {
        CHECK(begin_unbind(&scratch) && begin_unbind(&buffer));
        CHECK(!begin_unbind(&scratch) && !begin_unbind(&buffer));
        CHECK(!lkpi_pci_busmaster_quarantined(d) && !check_submission(d));
    }
}
