/* Host only. Inject the pinned LinuxKPI function bodies at build time.
 * No DDI, config-space, kernel, MMIO or driver calls. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "adln_pci_resources.h"
#include "fixtures/adln-npe-properties.h"

#define N(a) (sizeof (a) / sizeof (a[0]))
#define REQUIRE(c) do { if (!(c)) { \
    fprintf(stderr, "line %d rejected %s\n", __LINE__, #c); exit(1); \
} } while (0)

/* Values cross-checked against consumer12/i915_driver.macros in K02.
 * The minimal structures have host layout. No kernel layout claim. */
#define PCI_CONF_BASE0 0x10
#define PCI_CONF_BASE5 0x24
#define PCI_CONF_ROM 0x30
#define PCI_ROM_RESOURCE 6
#define PCI_REG_REG_G(x) ((x) & 0xff)
#define PCI_ADDR_MASK 0x03000000
#define PCI_ADDR_CONFIG 0
#define PCI_ADDR_IO 0x01000000
#define PCI_ADDR_MEM64 0x03000000
#define PCI_PREFETCH_B 0x40000000
#define IORESOURCE_IO 0x100
#define IORESOURCE_MEM 0x200
#define IORESOURCE_PREFETCH 0x2000
#define IORESOURCE_MEM_64 0x00100000

typedef unsigned int uint_t;
typedef struct {
    uint32_t pci_phys_hi, pci_phys_mid, pci_phys_low, pci_size_hi, pci_size_low;
} pci_regspec_t;
struct resource { uint64_t start, end; const char *name; unsigned long flags; };
struct replay_device {
    struct { const char *lkpi_name; } dev;
    struct resource resource[7];
    int lkpi_regnum[7];
};
typedef struct { const struct adln_oi_npe_input *in; unsigned reads, frees; } dev_info_t;
#define DDI_DEV_T_ANY (-2)
#define DDI_PROP_DONTPASS 1
#define DDI_PROP_SUCCESS 0
static dev_info_t dip;

static int
ddi_prop_lookup_int_array(int dev, dev_info_t *d, int flags, const char *name,
    int **data, uint_t *n)
{
    const uint32_t *p;
    const struct adln_oi_npe_input *in = d->in;
    REQUIRE(d == &dip && dev == DDI_DEV_T_ANY && flags == DDI_PROP_DONTPASS);
    if (!strcmp(name, "reg")) {
        p = in->reg;
        *n = (uint_t)in->reg_cells;
    } else {
        REQUIRE(!strcmp(name, "assigned-addresses"));
        p = in->assigned;
        *n = (uint_t)in->assigned_cells;
    }
    REQUIRE(sizeof (pci_regspec_t) == 5 * sizeof (int) && sizeof (int) == 4);
    *data = malloc(*n * sizeof (int));
    REQUIRE(*data != NULL);
    memcpy(*data, p, *n * sizeof (int));
    d->reads++;
    return DDI_PROP_SUCCESS;
}

static void
ddi_prop_free(void *p)
{
    free(p);
    dip.frees++;
}

/* Keep this type distinct from the host config reader's pci_dev. */
#define pci_dev replay_device
#include "pinned-bars.inc"
#undef pci_dev

static void
read_bars(struct replay_device *p, const struct adln_oi_npe_input *in)
{
    unsigned i;
    memset(p, 0, sizeof (*p));
    p->dev.lkpi_name = "46d4-replay";
    for (i = 0; i < N(p->resource); i++)
        p->lkpi_regnum[i] = -1;
    dip = (dev_info_t){ in, 0, 0 };
    lkpi_pci_bars(p, &dip);
    REQUIRE(dip.reads == 2 && dip.frees == dip.reads);
}

int
main(void)
{
    struct adln_oi_npe_input in = {
        { 0, 2, 0 }, 0x8086, 0x46d4, 0x030000, 1,
        capture_regs, capture_assigned, capture_ranges,
        N(capture_regs), N(capture_assigned), N(capture_ranges),
        UINT64_C(1) << 39 /* fixture lower bound only */
    };
    struct adln_pci_resource_inventory out;
    struct replay_device p;
    const int rn[] = { 1, -1, 2, -1, 3, -1, -1 };
    unsigned i;
    read_bars(&p, &in);
    REQUIRE(adln_oi_npe_resources(&in, &out) == ADLN_OK);
    REQUIRE(out.memory_slot_mask == 5 && out.io_slot_mask == 16 &&
        out.consumed_upper_slot_mask == 10 && out.legacy_vga_count == 3 &&
        out.rom_count == 0 && out.record_count == 7);
    for (i = 0; i < N(rn); i++) {
        const struct resource *r = p.resource + i;
        const struct adln_pci_resource_record *a;
        unsigned long flags;
        REQUIRE(p.lkpi_regnum[i] == rn[i]);
        if (rn[i] < 0) {
            REQUIRE(!r->flags && !r->start && !r->end && !r->name);
            continue;
        }
        a = &out.records[rn[i]];
        REQUIRE(a->bar_slot == i && a->rnumber == (unsigned)rn[i]);
        REQUIRE(r->start == a->bus_start && r->end >= r->start &&
            r->end - r->start + 1 == a->size);
        flags = a->kind == ADLN_PCI_RESOURCE_IO ? IORESOURCE_IO : IORESOURCE_MEM;
        if (a->is_64bit) flags |= IORESOURCE_MEM_64;
        if (a->prefetchable) flags |= IORESOURCE_PREFETCH;
        REQUIRE(r->flags == flags && r->name == p.dev.lkpi_name);
        printf("BAR%u rn=%d bus=0x%llx size=0x%llx flags=0x%lx MATCH\n",
            i, rn[i], (unsigned long long)r->start, (unsigned long long)a->size, flags);
    }
    /* Truncate the last legacy tuple. LinuxKPI can still report all BARs.
     * The ADL-N boundary must reject the entire malformed capture. */
    in.assigned_cells--;
    read_bars(&p, &in);
    REQUIRE(p.resource[0].flags && p.resource[2].flags && p.resource[4].flags);
    REQUIRE(adln_oi_npe_resources(&in, &out) != ADLN_OK);
    REQUIRE(!out.record_count && !out.memory_count);
    puts("29/30 assigned cells: LinuxKPI still reports 3 BARs, ADL-N rejected");
    return 0;
}
