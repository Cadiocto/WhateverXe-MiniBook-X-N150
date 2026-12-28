/*
 * RAM-only DDI fixture for the actual preprocessed owner callbacks.
 * The mock nexus deliberately does NOT exercise real NPE publication.
 * See check.sh for the separate real Gate path through A0/A1.
 */
extern int puts(const char *);
extern void abort(void);
#define CHECK(x) do { if (!(x)) { puts(#x); abort(); } } while (0)
static struct vgatext_softc sc;
static struct gfxp_fb_softc gfx;
static struct dev_info dev, parent, root;
static npe_panel_t panel;
static uint32_t bsm_lo = 0x80000000U, bsm_hi;
static uint16_t ggc_value = 0x0100;
static int dsm_reads, mismatch_at, fma_at;
static uint32_t mmio[1024], io_config = 0x3001U;
static uint64_t ggtt[65536], shadow[2250], aux[128];
static pci_regspec_t regs[7], assigned[6];
static int refs, depth, lock, cfg, maps, props, fault, observe_calls;
static uint64_t serial;
static hrtime_t now;
static uint8_t buffers[2];
fb_info_t fb_info;
#define DIP ((dev_info_t *)&dev)
#define CFG ((ddi_acc_handle_t)&cfg)
#define BAR ((ddi_acc_handle_t)mmio)
#define GTT ((ddi_acc_handle_t)ggtt)
enum {
	BAD_GFX = 1, BAD_FM, BAD_RANGE, BAD_CFG, BAD_PROPERTY, BAD_COMMAND,
	BAD_VID, BAD_SUB, BAD_REV, BAD_HEADER, BAD_BAR0, BAD_BAR2, BAD_BAR4,
	BAD_BAR4_ABSENT, BAD_BAR4_LATE, BAD_BAR5, BAD_IO_REG, BAD_IO_ASSIGN,
	BAD_IO_LENGTH, BAD_IO_MID, BAD_IO_POLICY, BAD_IO_TRUNCATED,
	BAD_VGA_REG, BAD_VGA_ASSIGN, BAD_VGA_DUP, BAD_VGA_LATE, BAD_MEM_HI,
	BAD_MAP1, BAD_MAP2, BAD_HANDLE, BAD_FMA, BAD_PLANE, BAD_FRAME,
	BAD_SERIAL, BAD_AUX, BAD_LATE_PITCH, BAD_FAST_FRAME, BAD_STALE,
	BAD_LATE_MMIO, BAD_IDENTITY, BAD_GTT, BAD_MAPPED, BAD_ACTIVE,
	BAD_RGB, BAD_ORDER, BAD_KEY, BAD_LIVE, BAD_LATE_LIVE, BAD_RETURN,
	RETAIN_FAILED, RETAIN_OK
};
int servicing_interrupt(void) { return (0); }
void membar_enter(void) { }
void membar_exit(void) { }
int mutex_tryenter(kmutex_t *m)
{
	CHECK(m == &gfx.lock && !lock);
	if (fault == BAD_GFX)
		return (0);
	return (++lock);
}
void mutex_exit(kmutex_t *m) { CHECK(m == &gfx.lock && lock-- == 1); }
dev_info_t *ddi_get_parent(dev_info_t *dip)
{
	return (dev_info_t *)(dip == DIP ? &parent : &root);
}
int ndi_devi_tryenter(dev_info_t *dip)
{
	CHECK(dip == (dev_info_t *)(depth ? &parent : &root));
	return (++depth > 0);
}
void ndi_devi_exit(dev_info_t *dip)
{
	CHECK(dip == (dev_info_t *)(--depth ? &parent : &root));
}
void ndi_hold_devi(dev_info_t *dip)
{
	CHECK(depth == 2 && dip == DIP && ++refs == 1);
}
void ndi_rele_devi(dev_info_t *dip)
{
	CHECK(!depth && dip == DIP && --refs == 0);
}
int ddi_get_instance(dev_info_t *dip) { CHECK(dip == DIP); return (0); }
void *ddi_get_soft_state(void *v, int i) { CHECK(!i); return (&sc); }
struct dev_ops *ddi_get_driver(dev_info_t *dip) { return (&vgatext_ops); }
void *ddi_get_driver_private(dev_info_t *dip) { return (&sc); }
int ddi_prop_lookup_int_array(dev_t d, dev_info_t *dip, uint_t flags,
    char *name, int **result, uint_t *n)
{
	CHECK(dip == DIP && flags == 1);
	if (*name == 'r') {
		*result = (int *)regs;
		*n = sizeof (regs) / sizeof (int);
	} else {
		if (fault == BAD_PROPERTY)
			return (-1);
		*result = (int *)assigned;
		*n = sizeof (assigned) / sizeof (int);
		if (fault == BAD_IO_TRUNCATED)
			*n = 10;
	}
	props++;
	return (0);
}
void ddi_prop_free(void *p) { CHECK(--props >= 0); }
int ddi_dev_regsize(dev_info_t *dip, uint_t idx, off_t *result)
{
	CHECK(idx == 1 && dip == DIP);
	*result = fault == BAD_RANGE ? 4096 : 0x1000000;
	return (0);
}
int ddi_fm_capable(dev_info_t *dip) { return (fault == BAD_FM ? 0 : 2); }
int pci_config_setup(dev_info_t *dip, ddi_acc_handle_t *h)
{
	if (fault == BAD_CFG)
		return (-1);
	CHECK(dip == DIP && ++cfg == 1);
	*h = CFG;
	return (0);
}
void pci_config_teardown(ddi_acc_handle_t *h)
{
	CHECK(*h == CFG && cfg-- == 1 && !maps);
	*h = 0;
}
int ddi_check_acc_handle(ddi_acc_handle_t h)
{
	CHECK(cfg && (h == CFG || h == BAR || h == GTT));
	return (fault == BAD_HANDLE && h == GTT ? -1 : 0);
}
void ddi_fm_acc_err_get(ddi_acc_handle_t h, ddi_fm_error_t *e, int version)
{
	CHECK(version == 1);
	e->fme_status = ((fault == BAD_FMA && h == GTT) ||
	    (fma_at && h == CFG && dsm_reads == fma_at)) ? -1 : 0;
}
uint8_t pci_config_get8(ddi_acc_handle_t h, off_t off)
{
	CHECK(h == CFG && (off == 8 || off == 14));
	return (fault == (off == 8 ? BAD_REV : BAD_HEADER));
}
uint16_t pci_config_get16(ddi_acc_handle_t h, off_t off)
{
	if (h == CFG && off == 0x50)
		return (ggc_value ^ (++dsm_reads == mismatch_at));
	CHECK(h == CFG && off == 4);
	return (fault == BAD_COMMAND ? 6 : 2);
}
uint32_t pci_config_get32(ddi_acc_handle_t h, off_t off)
{
	CHECK(h == CFG);
	switch (off) {
	case 0xc0: return (bsm_lo ^ (++dsm_reads == mismatch_at));
	case 0xc4: return (bsm_hi ^ (++dsm_reads == mismatch_at));
	case 0: return (0x46d48086U ^ (fault == BAD_VID));
	case 0x2c: return (0x80391e50U ^ (fault == BAD_SUB));
	case 0x10: return (0x04U ^ (fault == BAD_BAR0));
	case 0x14: return (0x60U ^ (fault == BAD_MEM_HI));
	case 0x18: return (0x0cU ^ (fault == BAD_BAR2));
	case 0x1c: return (0x40U);
	case 0x20:
		if (fault == BAD_BAR4_ABSENT)
			return (0);
		if (fault == BAD_BAR4_LATE && now)
			return (0x3041U);
		return (io_config ^ (fault == BAD_BAR4));
	case 0x24: return (fault == BAD_BAR5);
	}
	return (0);
}
int ddi_regs_map_setup(dev_info_t *dip, uint_t idx, caddr_t *addr,
    offset_t off, offset_t len, const ddi_device_acc_attr_t *attr,
    ddi_acc_handle_t *h)
{
	CHECK(dip == DIP && idx == 1 && cfg && !lock && !depth);
	CHECK(attr->devacc_attr_version == 2 &&
	    attr->devacc_attr_access == 2 && attr->devacc_attr_endian_flags == 1 &&
	    attr->devacc_attr_dataorder == 0);
	if (!maps) {
		CHECK(off == 0x73000 && len == sizeof (mmio));
		if (fault == BAD_MAP1)
			return (-1);
		*h = BAR;
		*addr = (caddr_t)mmio;
	} else {
		CHECK(maps == 1 && off == 0x800000 && len == sizeof (ggtt));
		if (fault == BAD_MAP2)
			return (-1);
		*h = GTT;
		*addr = (caddr_t)ggtt;
	}
	maps++;
	return (0);
}
void ddi_regs_map_free(ddi_acc_handle_t *h)
{
	CHECK(--maps >= 0 && *h == (maps ? GTT : BAR));
	*h = 0;
}
uint32_t ddi_get32(ddi_acc_handle_t h, uint32_t *p)
{
	CHECK(h == BAR && p >= mmio && p < mmio + 1024);
	return (*p);
}
uint64_t ddi_get64(ddi_acc_handle_t h, uint64_t *p)
{
	CHECK(h == GTT && p >= ggtt && p < ggtt + 65536);
	return (*p);
}
hrtime_t gethrtime(void) { return (now); }
clock_t drv_usectohz(clock_t n) { CHECK(n == 1000); return (1); }
void delay(clock_t ticks)
{
	CHECK(ticks == 1 && !lock);
	now += 1000000;
	if (fault != BAD_STALE)
		mmio[0x40/4] += fault == BAD_FAST_FRAME ? 5 : 1;
	if (fault == BAD_LATE_MMIO)
		mmio[0x188/4] = 0;
	if (fault == BAD_VGA_LATE)
		assigned[5].pci_size_low ^= 4096;
	if (fault == BAD_LATE_PITCH)
		fb_info.pitch++;
	if (fault == BAD_LATE_LIVE)
		mmio[0x1ac/4] ^= 4096;
}
int lkpi_npe_accept(dev_info_t *dip, void *arg) { abort(); return (-1); }
int lkpi_npe_drain_command(struct lkpi_npe_stage *s, dev_info_t *dip,
    const void *grant, uint64_t gen, uint16_t *value) { abort(); return (-1); }
static int observer(dev_info_t *dip, const npe_panel_t *p, uint64_t *s)
{
	CHECK(dip == DIP && p == &panel && !lock && !vgt_enter(&sc));
	observe_calls++;
	*s = fault == BAD_SERIAL ? 0 : ++serial;
	return (0);
}
int npe_display_isolate(dev_info_t *pdip, dev_info_t *dip, const npe_panel_t *p,
    npe_recipient_t recipient, void *arg)
{
	uint64_t f = 0;
	CHECK(pdip == (dev_info_t *)&parent && dip == DIP && p == &panel &&
	    p->driver == &vgatext_ops && p->observe == vgt_observe &&
	    arg == sc.npe_stage && recipient == lkpi_npe_accept && refs &&
	    !depth && maps == 2);
	if (p->observe(dip, p, &f))
		return (5);
	CHECK(f == serial && fault >= BAD_RETURN);
	if (fault >= RETAIN_FAILED)
		dev.devi_npe_audit.na_isolation = (void *)&sc;
	return (fault == RETAIN_FAILED ? 5 : 0);
}
/* Saved prtconf cells, independent of the modelled config space above. */
#include "adln-npe-properties.h"
_Static_assert(sizeof (regs) == sizeof (capture_regs), "CHUWI reg");
_Static_assert(sizeof (assigned) == sizeof (capture_assigned), "CHUWI assigned");
static void setup(void)
{
	uint_t i;
	dev = (struct dev_info){ .devi_node_state = DS_READY };
	sc = (struct vgatext_softc){ .devi = DIP, .gfxp_state = (void *)&gfx,
	    .npe_stage = (void *)&sc };
	gfx = (struct gfxp_fb_softc){ .devi = DIP, .flags = 1,
	    .fb_type = GFXP_BITMAP, .console = (union gfx_console *)&fb_info };
	panel = (npe_panel_t){ .observe = observer, .naux = 1,
	    .aux = { { .ggtt = aux, .pages = 128, .offset = 0xff80000 } },
	    .display = { .command = 2, .pages = 2250, .fb = 0x80100000,
	    .stolen = 0x80000000, .stolen_bytes = 0x2000000,
	    .cpu = { 0x6000000000ULL, 0x4000000000ULL },
	    .bus = { 0x6000000000ULL, 0x4000000000ULL }, .io_base = 0x3000,
	    .size = { 0x1000000, 0x10000000 }, .ggtt = shadow,
	    .aperture_offset = 4096 } };
	fb_info = (fb_info_t){ .pitch = 4800, .depth = 32, .bpp = 4,
	    .screen = { .x = 1200, .y = 1920 }, .fb_type = FB_TYPE_RGB,
	    .fb_size = 2250 * 4096, .fb = buffers, .shadow_fb = buffers + 1,
	    .rgb = { .red = { 16, 8 }, .green = { 8, 8 }, .blue = { 0, 8 } },
	    .paddr = 0x4000001000ULL };
	__builtin_memcpy(regs, capture_regs, sizeof (regs));
	__builtin_memcpy(assigned, capture_assigned, sizeof (assigned));
	switch (fault) {
	case BAD_IO_REG: regs[3].pci_phys_hi ^= 4; break;
	case BAD_IO_ASSIGN: assigned[2].pci_phys_low ^= 64; break;
	case BAD_IO_LENGTH: assigned[2].pci_size_low = regs[3].pci_size_low = 32; break;
	case BAD_IO_MID: assigned[2].pci_phys_mid = 1; break;
	case BAD_IO_POLICY: panel.display.io_base ^= 64; break;
	case BAD_VGA_REG: regs[4].pci_phys_low ^= 1; break;
	case BAD_VGA_ASSIGN: assigned[4].pci_phys_low ^= 1; break;
	case BAD_VGA_DUP:
		regs[5] = regs[4];
		assigned[4] = assigned[3];
		break;
	}
	for (i = 0; i < 2250; i++)
		ggtt[1 + i] = shadow[i] = 0x80100001U + i * 4096;
	for (i = 0; i < 128; i++)
		ggtt[65408 + i] = aux[i] = 0x81000001U + i * 4096;
	mmio[0x180/4] = 0x84000000U;
	mmio[0x188/4] = 75;
	mmio[0x190/4] = (1919U << 16) | 1199U;
	mmio[0x19c/4] = 4096;
	mmio[0x1ac/4] = fault == BAD_LIVE ? 0 : 4096;
	if (fault == BAD_RGB)
		fb_info.rgb.red.pos = 0;
	if (fault == BAD_ORDER)
		mmio[0x180/4] |= 1U << 20;
	if (fault == BAD_KEY)
		mmio[0x180/4] |= 1U << 21;
	mmio[0x40/4] = fault == BAD_FRAME ? 0xffffffffU : 7;
	if (fault == BAD_PLANE)
		mmio[0x180/4] |= 1024;
	if (fault == BAD_AUX)
		ggtt[65535] ^= 4096;
	if (fault == BAD_GTT)
		ggtt[2250] ^= 4096;
	if (fault == BAD_IDENTITY)
		assigned[0].pci_phys_low ^= 4096;
	if (fault == BAD_ACTIVE || fault == BAD_MAPPED) {
		CHECK(vgt_enter(&sc));
		if (fault == BAD_MAPPED)
			vgt_exit(&sc, B_TRUE);
	}
	now = observe_calls = 0;
}
int main(void)
{
	uint_t i;
	fault = RETAIN_OK;
	setup();
	sc.npe_panel = &panel;
	sc.npe_cfg = CFG;
	cfg = 1;
	CHECK(vgt_regs(DIP, &panel.display));
#ifdef TL13_PRIOR
	/* Prior console policy against the same captured property arrays.
	 * Its configuration check required BAR4 to be zero. */
	CHECK(!vgt_config(&sc));
	io_config = 0;
	CHECK(vgt_config(&sc));
	CHECK(!maps && !props);
	panel.display.stolen += 1ULL << 32;
	CHECK(vgt_config(&sc));
	puts("PRIOR owner accepted mismatched upper 32 bits of stolen base");
	puts("PRIOR c893 RAM: properties accepted, matching BAR4 0x3001 refused, zero accepted");
	return (0);
#endif
	CHECK(vgt_config(&sc));
	/* DDI and the panel owner are independent inputs. */
	for (i = 1; i <= 6; i++) {
		dsm_reads = 0;
		mismatch_at = i;
		CHECK(!vgt_config(&sc));
		mismatch_at = 0;
		dsm_reads = 0;
		fma_at = i;
		CHECK(!vgt_config(&sc));
		fma_at = 0;
	}
	for (i = 0; i < 256; i++) {
		ggc_value = i << 8;
		panel.display.stolen_bytes =
		    (i < 240 ? i * 32ULL : (i - 239) * 4ULL) << 20;
		CHECK(!!vgt_config(&sc) == !!(i && i != 240 && i != 241));
		panel.display.stolen_bytes ^= 4096;
		CHECK(!vgt_config(&sc));
	}
	ggc_value = 0x100;
	panel.display.stolen_bytes = 0x2000000;
	bsm_hi = 1;
	CHECK(!vgt_config(&sc));
	panel.display.stolen += 1ULL << 32;
	CHECK(!vgt_config(&sc));
	panel.display.fb += 1ULL << 32;
	CHECK(vgt_config(&sc));
	panel.display.fb = panel.display.stolen + 0x2000000 - 2250 * 4096;
	CHECK(vgt_config(&sc));
	panel.display.fb += 4096;
	CHECK(!vgt_config(&sc));
	panel.display.fb = panel.display.stolen - 4096;
	CHECK(!vgt_config(&sc));
	bsm_hi = 0;
	panel.display.stolen = 0x80000000U;
	panel.display.fb = 0x80100000U;
	CHECK(vgt_config(&sc));
	puts("PASS c893 live DSM: 256 GMS, 256 mismatches, 6 torn reads, 6 FMA, 64-bit bounds");
	/* Verify a non-default aligned assignment, then drift one bit at
	 * a time in each independent source. No port operations. */
	panel.display.io_base = assigned[2].pci_phys_low = 0x3040;
	io_config = 0x3041;
	CHECK(vgt_config(&sc));
	for (i = 0; i < 32; ++i) {
		uint32_t bit = 1U << i;
		io_config ^= bit;
		CHECK(!vgt_config(&sc));
		io_config ^= bit;
		assigned[2].pci_phys_low ^= bit;
		CHECK(!vgt_config(&sc));
		assigned[2].pci_phys_low ^= bit;
		panel.display.io_base ^= bit;
		CHECK(!vgt_config(&sc));
		panel.display.io_base ^= bit;
	}
	CHECK(vgt_config(&sc) && !maps && !props);
	io_config = 0x3001U;
	cfg = 0;
	puts("PASS c893 RAM: captured and moved BAR4, 96 single-bit changes refused");
	for (fault = 1; fault <= RETAIN_OK; fault++) {
		int error;
		struct lkpi_npe_stage *stage = (void *)&panel;
		setup();
		CHECK(vgatext_npe_transfer(DIP, &panel, 3, 0) != 0);
		CHECK(vgatext_npe_transfer(DIP, &panel, 3, &stage) != 0 &&
		    stage == (void *)&panel);
		stage = 0;
		error = vgatext_npe_transfer(DIP, &panel, 3, &stage);
		CHECK(stage == (fault == RETAIN_OK ? sc.npe_stage : 0));
		CHECK((error == 0) == (fault == RETAIN_OK));
		CHECK(!props && !depth && !lock && now <= 50000000);
		if (fault < RETAIN_FAILED) {
			CHECK(!refs && !cfg && !maps && !panel.driver &&
			    panel.observe == observer && !sc.npe_panel &&
			    sc.npe_busy == (fault == BAD_ACTIVE ? 1 :
			    fault == BAD_MAPPED ? 1U << 30 : 0));
			continue;
		}
		CHECK(refs == 1 && cfg == 1 && maps == 2 && !vgt_enter(&sc) &&
		    observe_calls == 1 && vgatext_npe_transfer(DIP, &panel, 3, &stage) != 0);
		/* New RAM fixture; no production unpin exists after publication. */
		refs = cfg = maps = 0;
	}
	cfg = 1;
	for (i = 1; i <= 2250; i++) {
		ggtt[i] ^= 1;
		CHECK(!vgt_ptes(&sc, 4096, shadow, 2250));
		ggtt[i] ^= 1;
	}
	CHECK(!vgt_ptes(&sc, 4096, shadow, 65536));
	CHECK(!vgt_ptes(&sc, 0x10000000, shadow, 1));
	CHECK(!vgt_ptes(&sc, 1, shadow, 1));
	CHECK(vgt_ptes(&sc, 4096, shadow, 2250));
	_Static_assert(RETAIN_FAILED == 50, "count console refusals");
	puts("PASS c893 vgatext CHUWI RAM transfer: 49 refusals, 2 retained, 2250 PTE mutations");
	return (0);
}
