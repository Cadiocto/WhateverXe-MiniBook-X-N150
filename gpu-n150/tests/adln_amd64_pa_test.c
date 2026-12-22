/* Host only. All bit widths, resource inventories and addresses are synthetic. */
#include <stdio.h>
#include <limits.h>
#include <linux/pci.h>
#include "adln_bar_inventory.h"

static unsigned int checks, failures, reads;
#define CHECK(test) do { \
	++checks; \
	if (!(test)) { \
		++failures; \
		fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #test); \
	} \
} while (0)

int
pci_read_config_word(const struct pci_dev *d, int where, u16 *v)
{
	++reads;
	if (where != ADLN_CFG_GGC)
		return (-22);
	*v = d->ggc;
	return (0);
}

int
pci_read_config_dword(const struct pci_dev *d, int where, u32 *v)
{
	++reads;
	if (where == d->fail_offset)
		return (d->fail_error);
	if (where == ADLN_CFG_BSM_DW0)
		*v = d->bsm_dw0;
	else if (where == ADLN_CFG_BSM_DW1)
		*v = d->bsm_dw1;
	else
		return (-22);
	return (0);
}

static struct pci_dev
device(uint64_t base)
{
	struct pci_dev d = { 0 };
	d.vendor = 0x8086;
	d.device = 0x46d4;
	d.ggc = 0x0200; /* 64 MiB */
	d.bsm_dw0 = (u32)base;
	d.bsm_dw1 = (u32)(base >> 32);
	return (d);
}

static struct adln_range
span(uint64_t base, uint64_t size)
{
	struct adln_range r = { base, size, base + size };
	return (r);
}

static int
empty(const struct adln_range *r)
{
	return (!(r->start | r->size | r->end_exclusive));
}

static int
blank(const struct adln_stolen_candidate *c)
{
	return (empty(&c->stolen) && !c->resource_end_inclusive &&
	    !c->phys_addr_limit_exclusive);
}

static void
boundaries(void)
{
	static const unsigned int bad[] = { 0, 1, 12, 31, 53, 63, 64, 255, UINT_MAX };
	uint64_t limit, last, expected, size = 64 * ADLN_MIB;
	struct adln_stolen_candidate c = { { 1, 2, 3 }, 4, 5 };
	struct pci_dev d = device(UINT64_C(0x40000000));
	struct adln_range out = { 1, 2, 3 };
	struct adln_pci_cfg_reader rd = { NULL, NULL, NULL };
	unsigned int i;

	CHECK(adln_amd64_pa_limit(36, NULL, NULL) == ADLN_EINVAL);
	CHECK(adln_amd64_stolen_prepare(&d, 36, NULL, NULL) == ADLN_EINVAL);
	for (i = 0; i < sizeof (bad) / sizeof (bad[0]); ++i) {
		limit = UINT64_MAX;
		CHECK(adln_amd64_pa_limit(bad[i], NULL, &limit) == ADLN_ERANGE);
		CHECK(limit == 0);
		CHECK(adln_amd64_stolen_prepare(&d, bad[i], NULL, &c) == ADLN_ERANGE);
		CHECK(blank(&c) && reads == 0);
	}
	CHECK(adln_illumos_pci_decode_stolen(NULL, UINT64_MAX, &out) == ADLN_EINVAL);
	CHECK(empty(&out));
	out = span(4096, 4096);
	CHECK(adln_stolen_decode(NULL, &out) == ADLN_EINVAL);
	CHECK(empty(&out));
	out = span(4096, 4096);
	CHECK(adln_stolen_decode(&rd, &out) == ADLN_EINVAL);
	CHECK(empty(&out));
	CHECK(reads == 0);
	expected = UINT64_C(0x100000000);
	for (i = 32; i <= 52; ++i, expected *= 2) {
		last = expected / 4096 - 1;
		CHECK(adln_amd64_pa_limit(i, NULL, &limit) == ADLN_OK);
		CHECK(limit == expected);
		CHECK(adln_amd64_pa_limit(i, &last, &limit) == ADLN_OK);
		CHECK(limit == expected);
		d = device(expected - size);
		reads = 0;
		CHECK(adln_amd64_stolen_prepare(&d, i, &last, &c) == ADLN_OK);
		CHECK(reads == 3 && c.phys_addr_limit_exclusive == expected);
		CHECK(c.stolen.start == expected - size && c.stolen.size == size);
		CHECK(c.stolen.end_exclusive == expected);
		CHECK(c.resource_end_inclusive == expected - 1);
		CHECK(adln_range_validate(&c.stolen, expected - 1, ADLN_BSM_ALIGN) == ADLN_ERANGE);
		d = device(expected - size + ADLN_MIB);
		CHECK(adln_amd64_stolen_prepare(&d, i, &last, &c) == ADLN_ERANGE);
		CHECK(blank(&c));
		d = device(expected);
		CHECK(adln_amd64_stolen_prepare(&d, i, NULL, &c) == ADLN_ERANGE);
		CHECK(blank(&c));
		reads = 0;
		++last;
		CHECK(adln_amd64_stolen_prepare(&d, i, &last, &c) == ADLN_ERANGE);
		CHECK(blank(&c) && reads == 0);
		last -= 2;
		CHECK(adln_amd64_stolen_prepare(&d, i, &last, &c) == ADLN_ERANGE);
		CHECK(blank(&c) && reads == 0);
	}
	/* A DMA mask or PPGTT width is never a source of CPU bits here. */
	last = UINT64_MAX;
	CHECK(adln_amd64_pa_limit(39, &last, &limit) == ADLN_ERANGE);
	CHECK(limit == 0);
	d = device(UINT64_C(0x40000000));
	CHECK(adln_amd64_stolen_prepare(&d, 39, NULL, &c) == ADLN_OK);
	d.fail_offset = ADLN_CFG_BSM_DW1;
	d.fail_error = -19;
	CHECK(adln_amd64_stolen_prepare(&d, 39, NULL, &c) == -19);
	CHECK(blank(&c));
	CHECK(adln_amd64_stolen_prepare(NULL, 39, NULL, &c) == ADLN_EINVAL);
	CHECK(blank(&c));
	printf("PA, PFN, adapter and output checks: %u\n", checks);
}

static void
inventory(void)
{
	const unsigned int before = checks;
	struct pci_dev d = device(UINT64_C(0x40000000));
	struct adln_stolen_candidate c;
	struct adln_memory_bar bars[3];
	struct adln_range fb = span(0x80000000U, 0x200000U);
	struct adln_range phys = span(0x40000000U, 0x200000U);
	struct adln_range old[2];
	/* This synthetic independent manifest represents slots 0 and 2. */
	const unsigned int mask = 0x05;
#define TEST(m, a, n) adln_amd64_fb_preflight(&c, &fb, &phys, m, a, bars, n)
	CHECK(adln_amd64_stolen_prepare(&d, 36, NULL, &c) == ADLN_OK);
	bars[0].slot = 2;
	bars[0].prefetchable = 1;
	bars[0].cpu = span(0x80000000U, 0x10000000U);
	bars[1].slot = 0;
	bars[1].prefetchable = 0;
	bars[1].cpu = span(0x43000000U, 0x1000000U);
	old[0] = bars[0].cpu;
	old[1] = bars[1].cpu;
	CHECK(adln_framebuffer_guard_validate(&fb, &phys, &c.stolen, &old[0], old, 2) == ADLN_EOVERLAP);
	CHECK(adln_framebuffer_guard_validate(&fb, &phys, &c.stolen, &old[0], old, 1) == ADLN_OK);
	CHECK(TEST(mask, 2, 1) == ADLN_EINVAL);
	CHECK(TEST(mask, 2, 2) == ADLN_EOVERLAP);
	bars[1].cpu = span(0x44000000U, 0x1000000U);
	CHECK(TEST(mask, 2, 2) == ADLN_OK);
	bars[0].prefetchable = 2;
	CHECK(TEST(mask, 2, 2) == ADLN_EINVAL);
	bars[0].prefetchable = 1;
	CHECK(TEST(mask, 0, 2) == ADLN_ENOTCONTAINED);
	CHECK(TEST(0, 2, 2) == ADLN_EINVAL);
	CHECK(TEST(0x45, 2, 2) == ADLN_EINVAL);
	CHECK(TEST(4, 2, 2) == ADLN_EINVAL);
	CHECK(TEST(mask, 1, 2) == ADLN_EINVAL);
	CHECK(TEST(mask, UINT_MAX, 2) == ADLN_EINVAL);
	CHECK(TEST(mask, 2, 0) == ADLN_EINVAL);
	CHECK(TEST(mask, 2, 7) == ADLN_EINVAL);
	bars[2] = bars[1];
	CHECK(TEST(mask, 2, 3) == ADLN_EINVAL);
	bars[2].slot = UINT_MAX;
	CHECK(TEST(mask, 2, 3) == ADLN_EINVAL);
	bars[1].cpu = span(0x8ff00000U, 0x1000000U);
	CHECK(TEST(mask, 2, 2) == ADLN_EOVERLAP);
	bars[1].cpu = span(UINT64_C(0x1000000000), 0x1000000U);
	CHECK(TEST(mask, 2, 2) == ADLN_ERANGE);
	bars[1].cpu = span(0x3f000000U, 0x1000000U);
	CHECK(TEST(mask, 2, 2) == ADLN_OK);
	fb = span(0x80000001U, 0x200000U);
	CHECK(TEST(mask, 2, 2) == ADLN_EALIGN);
	fb = span(0x80000000U, 0x100000U);
	CHECK(TEST(mask, 2, 2) == ADLN_ESIZE);
	fb = span(0x80000000U, 0x200000U);
	phys = span(0x44000000U, 0x200000U);
	CHECK(TEST(mask, 2, 2) == ADLN_ENOTCONTAINED);
	phys = span(0x40000000U, 0x200000U);
	c.resource_end_inclusive++;
	CHECK(TEST(mask, 2, 2) == ADLN_EINVAL);
	c.resource_end_inclusive--;
	c.phys_addr_limit_exclusive--;
	CHECK(TEST(mask, 2, 2) == ADLN_ERANGE);
#undef TEST
	printf("BAR inventory and FB checks: %u\n", checks - before);
}

int
main(void)
{
	boundaries();
	inventory();
	printf("Synthetic C host checks: %u, failures: %u\n", checks, failures);
	return (failures != 0);
}
