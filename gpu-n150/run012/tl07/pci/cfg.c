/* Linux host fixture. No driver entry points, no real device or DDI. */
#include "lkpi_internal.h"
static kthread_t *test_thread = (kthread_t *)1;
#undef curthread
#define curthread test_thread
#include <lkpi_pci.c>

extern int host_printf(const char *, ...) __asm__("printf");
extern void host_exit(int) __asm__("exit") __attribute__((noreturn));
#define CHECK(x) do { if (!(x)) { host_printf("line %u: %s\n", __LINE__, #x); host_exit(1); } } while (0)
extern bool check_submission(struct pci_dev *);
static struct lkpi_pdev lp;
static struct lkpi_pci_grant grant;
static unsigned depth, calls, fail_at, channel, tx, leaks, next_op;
static u16 command;
static unsigned between, between_leaks;
static bool unbind, fixed, intermediate;

/* Same lock-free admissions as the driver. Simulate preemption by a new
 * user just after the first error was reported by the provider. */
static bool ticket(struct pci_dev *d)
{
	if (!unbind)
		return check_submission(d);
	if (lkpi_pci_unbind_enter(d))
		return false;
	lkpi_pci_io_exit(d);
	return true;
}
void lkpi_device_fini(struct device *d) { CHECK(false); }
void kmem_free(void *p, size_t n) { CHECK(false); }
void (mutex_destroy)(kmutex_t *m) { CHECK(false); }
void ndi_rele_devi(dev_info_t *d) { CHECK(false); }
void pci_config_teardown(ddi_acc_handle_t *h) { CHECK(false); }
void mutex_enter(kmutex_t *m) { CHECK(m == &lp.lp_cmd_lock && depth++ == 0); }
void mutex_exit(kmutex_t *m) { CHECK(m == &lp.lp_cmd_lock && depth-- == 1); }
void lkpi_dev_printk(const char *lv, const struct device *d, const char *fmt, ...) { CHECK(d == &lp.lp_pdev.dev); }
int mutex_tryenter(kmutex_t *m) { mutex_enter(m); return 1; }
void delay(clock_t ticks) { CHECK(false); }
int servicing_interrupt(void) { return 0; }
hrtime_t gethrtime(void) { return 1; }
bool lkpi_io_pending(void *owner, unsigned n) { CHECK(owner == &lp && n == 0); return false; }
int lkpi_dma_stop_status(struct device *d, uint_t *active)
{
	CHECK(d == &lp.lp_pdev.dev && depth);
	*active = 0;
	return 0;
}
int lkpi_dma_freeze(struct device *d, uint_t active, uint64_t gen)
{
	CHECK(d == &lp.lp_pdev.dev && !active && gen == grant.generation && !depth);
	return 0;
}
int i_ddi_npe_retire_v2(dev_info_t *d, const void *g, uint64_t gen, uint_t op, uint64_t *ret)
{
	CHECK(d == grant.dip && g == &grant && gen == grant.generation && op == next_op++);
	CHECK(depth == (op == 0 || op == 5));
	*ret = op ? gen : 0;
	return 0;
}
int ddi_check_acc_handle(ddi_acc_handle_t h)
{
	CHECK(depth && h == lp.lp_pdev.lkpi_cfg);
	calls++;
	return (channel & 1) && calls == fail_at ? DDI_FAILURE : DDI_SUCCESS;
}
void ddi_fm_acc_err_get(ddi_acc_handle_t h, ddi_fm_error_t *e, int version)
{
	CHECK(depth && h == lp.lp_pdev.lkpi_cfg);
	if ((channel & 1) && calls == fail_at && lp.lp_mutated) {
		uint32_t phase = lkpi_io_read(&lp);
		bool allowed = ticket(&lp.lp_pdev);
		between++;
		between_leaks += allowed;
		CHECK(allowed == !fixed && lkpi_io_read(&lp) == phase);
	}
	e->fme_status = (channel & 2) && calls == fail_at ? DDI_FM_UNKNOWN : DDI_FM_OK;
}
uint8_t pci_config_get8(ddi_acc_handle_t h, off_t o) { CHECK(false); }
uint32_t pci_config_get32(ddi_acc_handle_t h, off_t o) { CHECK(false); }
void pci_config_put8(ddi_acc_handle_t h, off_t o, uint8_t v) { CHECK(false); }
void pci_config_put32(ddi_acc_handle_t h, off_t o, uint32_t v) { CHECK(false); }
uint16_t pci_config_get16(ddi_acc_handle_t h, off_t o)
{
	CHECK(depth && h == lp.lp_pdev.lkpi_cfg);
	if (o == PCI_COMMAND) return command;
	CHECK(o == 0x40);
	tx++;
	return 123;
}
void pci_config_put16(ddi_acc_handle_t h, off_t o, uint16_t v)
{
	CHECK(depth && h == lp.lp_pdev.lkpi_cfg);
	if (o == PCI_COMMAND) { command = v; return; }
	CHECK(o == 0x40 && v == 123);
	tx++;
}
static struct pci_dev *setup(void)
{
	struct pci_dev *d = &lp.lp_pdev;
	next_op = depth = calls = fail_at = channel = tx = 0;
	command = PCI_COMMAND_MEMORY;
	grant = (struct lkpi_pci_grant){ .dip = (dev_info_t *)&grant, .command = command, .generation = 12 };
	lp = (struct lkpi_pdev){ .lp_grant = &grant, .lp_expected_command = command,
	    .lp_cmd_thread = curthread, .lp_busy_thread = curthread,
	    .lp_driver_held = true, .lp_cfg_fma = true, .lp_probe_started = true };
	d->dev.lkpi_dip = grant.dip;
	d->dev.release = lkpi_pci_dev_release;
	d->lkpi_cfg = (ddi_acc_handle_t)&lp;
	d->cfg_size = 256;
	return d;
}
int main(int argc, char **argv)
{
	CHECK(argc == 2);
	fixed = argv[1][0] == 'f';
	intermediate = argv[1][0] == 'i';
	struct pci_dev *d = setup();
	u16 value = 0;
	channel = fail_at = 1;
	CHECK(pci_read_config_word(d, 0x40, &value) == -EIO && lp.lp_cfg_fault);
	CHECK(!lp.lp_mutated && !lkpi_io_read(&lp) && !depth);
	for (int op = 0; op != 3; op++)
	for (int ch = 1; ch <= 3; ch++)
	for (int at = 1; at <= 2; at++) {
		d = setup();
		CHECK(!lkpi_pci_busmaster_claim(d) && lp.lp_mutated && command == (PCI_COMMAND_MEMORY | PCI_COMMAND_MASTER));
		CHECK(pci_read_config_word(d, 0x41, &value) == -EINVAL);
		CHECK(!pci_read_config_word(d, 0x40, &value) && value == 123);
		CHECK(lkpi_pci_busmaster_owned(d) && check_submission(d));
		unbind = op == 2;
		/* Exercise the actual STOP and release. All providers are mocks. */
		if (unbind) {
			CHECK(!lkpi_pci_stop_begin(d));
			CHECK(!lkpi_pci_busmaster_release(d, true));
			CHECK(next_op == 6 && command == PCI_COMMAND_MEMORY && !check_submission(d));
			CHECK(lkpi_pci_unbind_generation(d) == grant.generation);
		}
		CHECK(!(unbind ? lkpi_pci_unbind_enter(d) : lkpi_pci_io_enter(d)));
		uint32_t phase = lkpi_io_read(&lp);
		calls = tx = 0;
		channel = ch;
		fail_at = at;
		int status = op == 1 ? pci_write_config_word(d, 0x40, 123) :
		    pci_read_config_word(d, 0x40, &value);
		CHECK(status == -EIO && lp.lp_cfg_fault && calls == at && tx == at-1);
		CHECK(op == 1 || value == (u16)~0);
		/* Test immediately. No separate call to the quarantine poll first. */
		bool allowed = ticket(d);
		leaks += allowed;
		CHECK(allowed == !(fixed || intermediate));
		CHECK(lkpi_pci_busmaster_owned(d) == (allowed && !unbind));
		CHECK(lkpi_pci_unbind_ok(d) == allowed);
		if (fixed || intermediate) phase |= LKPI_IO_STOP | LKPI_IO_FAULT;
		CHECK(lkpi_io_read(&lp) == phase);
		lkpi_pci_io_exit(d);
		CHECK(lkpi_io_read(&lp) == phase-1);
		CHECK(pci_read_config_word(d, 0x40, &value) == -EIO && calls == at && tx == at-1);
		CHECK(lkpi_pci_busmaster_quarantined(d) && !check_submission(d) && !depth);
	}
	CHECK(between == 12);
	host_printf("%s: fresh submission or unbind after failed status %u/18, between FMA calls %u/%u\n",
	    argv[1], leaks, between_leaks, between);
	return 0;
}
