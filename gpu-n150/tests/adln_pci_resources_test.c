#include "adln_pci_resources.h"
#include <stdio.h>
#include <string.h>

#define VENDOR 0x8086U
#define DEVICE 0x46d4U
#define BUS 0x2aU
#define DEV 0x0fU
#define FUNC 2U
#define BDFR ((BUS << 16) | (DEV << 11) | (FUNC << 8))
#define MEM64 (BDFR | ADLN_PCI_MEM64_ADDR | ADLN_PCI_PREFETCH_MASK | 0x10U)
#define MEM32 (BDFR | ADLN_PCI_MEM32_ADDR | 0x18U)
#define IO32  (BDFR | ADLN_PCI_IO_ADDR | 0x20U)
#define ROM32 (BDFR | ADLN_PCI_MEM32_ADDR | ADLN_PCI_ROM_REG)
#define VGA_MEM (BDFR | ADLN_PCI_MEM32_ADDR | ADLN_PCI_ALIAS_MASK | ADLN_PCI_RELOC_MASK)
#define VGA_IO  (BDFR | ADLN_PCI_IO_ADDR | ADLN_PCI_ALIAS_MASK | ADLN_PCI_RELOC_MASK)
#define GENERIC_ALIAS (BDFR | ADLN_PCI_MEM32_ADDR | ADLN_PCI_ALIAS_MASK | ADLN_PCI_RELOC_MASK)

static unsigned int checks, failures;
#define CHECK(x) do { \
    ++checks; \
    if (!(x)) { \
        ++failures; \
        (void)fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); \
    } \
} while (0)

static void
put_tuple(uint32_t *p, uint32_t hi, uint64_t base, uint64_t size)
{
    p[0] = hi;
    p[1] = (uint32_t)(base >> 32);
    p[2] = (uint32_t)base;
    p[3] = (uint32_t)(size >> 32);
    p[4] = (uint32_t)size;
}

static void
put_reloc(uint32_t *r, uint32_t *a, uint32_t hi, uint64_t base, uint64_t size)
{
    put_tuple(r, hi, 0, size);
    put_tuple(a, hi, base, size);
}

static void
fixture(uint32_t reg[45], uint32_t assigned[20],
    struct adln_nexus_window windows[2], struct adln_pci_bdf *bdf)
{
    memset(reg, 0, 45 * sizeof (reg[0]));
    memset(assigned, 0, 20 * sizeof (assigned[0]));
    *bdf = (struct adln_pci_bdf){ BUS, DEV, FUNC };
    put_tuple(&reg[0], BDFR | ADLN_PCI_CONFIG_ADDR, 0, 0x1000);
    put_reloc(&reg[5], &assigned[0], MEM64,
        UINT64_C(0x100000000), UINT64_C(0x10000000));
    put_reloc(&reg[10], &assigned[5], MEM32,
        UINT64_C(0x80000000), UINT64_C(0x10000000));
    put_reloc(&reg[15], &assigned[10], IO32,
        UINT64_C(0x3000), UINT64_C(0x100));
    put_reloc(&reg[20], &assigned[15], ROM32,
        UINT64_C(0xc0000000), UINT64_C(0x20000));
    /* PCI_HARDDEC_VGA is three reg entries. Their indices are supplied
     * independently, and these synthetic tuples model non-relocatable
     * aliased I/O/memory ranges. They are never exposed as standard BARs. */
    put_tuple(&reg[25], VGA_IO, UINT64_C(0x3b0), UINT64_C(0x0c));
    put_tuple(&reg[30], VGA_IO, UINT64_C(0x3c0), UINT64_C(0x20));
    put_tuple(&reg[35], VGA_MEM, UINT64_C(0xa0000), UINT64_C(0x20000));
    put_tuple(&reg[40], GENERIC_ALIAS, UINT64_C(0xe0000), UINT64_C(0x10000));
    windows[0] = (struct adln_nexus_window){
        ADLN_PCI_MEM64_ADDR, ADLN_TRANSLATION_RANGES,
        UINT64_C(0x100000000), UINT64_C(0x80000000), UINT64_C(0x10000000), 1
    };
    windows[1] = (struct adln_nexus_window){
        ADLN_PCI_MEM32_ADDR, ADLN_TRANSLATION_RANGES,
        UINT64_C(0x80000000), UINT64_C(0xa0000000), UINT64_C(0x10000000), 0
    };
}

static const unsigned int vga_rnumbers[ADLN_PCI_HARDDEC_VGA] = { 5, 6, 7 };

static int
parse(const uint32_t *reg, size_t reg_cells,
    const uint32_t *assigned, size_t assigned_cells,
    const struct adln_pci_bdf *bdf, const struct adln_nexus_window *windows,
    size_t nwin, struct adln_pci_resource_inventory *out,
    uint8_t memmask, uint8_t iomask, size_t roms, size_t aliases,
    const unsigned int *vga, size_t nvga)
{
    return adln_pci_resources_parse(reg, reg_cells, assigned, assigned_cells,
        VENDOR, DEVICE, bdf, memmask, iomask, roms, aliases, vga, nvga,
        windows, nwin, UINT64_C(1) << 40, out);
}

static int
is_zero_inventory(const struct adln_pci_resource_inventory *v)
{
    const unsigned char *p = (const unsigned char *)v;
    size_t i;
    for (i = 0; i < sizeof (*v); ++i)
        if (p[i] != 0)
            return (0);
    return (1);
}

static void
successful_inventory(void)
{
    uint32_t reg[45], assigned[20];
    struct adln_nexus_window windows[2];
    struct adln_pci_bdf bdf;
    struct adln_pci_resource_inventory out;
    int e;

    fixture(reg, assigned, windows, &bdf);
    memset(&out, 0xa5, sizeof (out));
    e = parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3);
    (void)printf("success parse rc=%d\n", e);
    CHECK(e == ADLN_OK);
    CHECK(out.record_count == 9);
    CHECK(out.memory_count == 2);
    CHECK(out.memory_slot_mask == 0x05);
    CHECK(out.io_slot_mask == 0x10);
    CHECK(out.consumed_upper_slot_mask == 0x02);
    CHECK(out.rom_count == 1 && out.alias_count == 1);
    CHECK(out.legacy_vga_count == 3);
    CHECK(out.memory_rnumber[0] == 1); /* BAR0's reg tuple position */
    CHECK(out.memory_rnumber[2] == 2); /* BAR2's reg tuple position */
    CHECK(out.io_rnumber[4] == 3);     /* BAR4, not a renumbered BAR id */
    CHECK(out.memory_bars[0].slot == 0);
    CHECK(out.memory_bars[0].cpu.start == UINT64_C(0x80000000));
    CHECK(out.memory_bars[0].cpu.end_exclusive == UINT64_C(0x90000000));
    CHECK(out.memory_bars[1].slot == 2);
    CHECK(out.memory_bars[1].cpu.start == UINT64_C(0xa0000000));
    CHECK(out.records[1].rnumber == 1 && out.records[1].bar_slot == 0);
    CHECK(out.records[2].rnumber == 2 && out.records[2].bar_slot == 2);
    CHECK(out.records[3].kind == ADLN_PCI_RESOURCE_IO);
    CHECK(out.records[4].kind == ADLN_PCI_RESOURCE_ROM);
    CHECK(out.records[5].kind == ADLN_PCI_RESOURCE_LEGACY_VGA);
    CHECK(out.records[6].kind == ADLN_PCI_RESOURCE_LEGACY_VGA);
    CHECK(out.records[7].kind == ADLN_PCI_RESOURCE_LEGACY_VGA);
    CHECK(out.records[8].kind == ADLN_PCI_RESOURCE_ALIAS);
}

static void
negative_regressions(void)
{
    uint32_t reg[50], assigned[25], bad[25];
    struct adln_nexus_window windows[3];
    struct adln_pci_bdf bdf;
    struct adln_pci_resource_inventory out;
    int e;

    fixture(reg, assigned, windows, &bdf);
    e = parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3);
    CHECK(e == ADLN_OK);

    memset(&out, 0xa5, sizeof (out));
    CHECK(parse(reg, 44, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    memset(&out, 0xa5, sizeof (out));
    CHECK(parse(reg, 45, assigned, 19, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    CHECK(adln_pci_resources_parse(reg, 45, assigned, 20, VENDOR,
        DEVICE + 1, &bdf, 0x05, 0x10, 1, 1, vga_rnumbers, 3,
        windows, 2, UINT64_C(1) << 40, &out) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x01, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x15, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x05, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));

    /* Duplicate assigned-addresses key. */
    memcpy(bad, assigned, sizeof (assigned));
    memcpy(&bad[20], &assigned[0], 5 * sizeof (uint32_t));
    CHECK(parse(reg, 45, bad, 25, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EOVERLAP);
    CHECK(is_zero_inventory(&out));
    /* Missing mapping for relocatable memory BAR0. */
    CHECK(parse(reg, 45, &assigned[5], 15, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_ENOTCONTAINED);
    CHECK(is_zero_inventory(&out));
    /* Assigned tuple for the correct BDFR but wrong address space type. */
    memcpy(bad, assigned, sizeof (assigned));
    bad[0] = (bad[0] & ~ADLN_PCI_ADDR_MASK) | ADLN_PCI_MEM32_ADDR;
    CHECK(parse(reg, 45, bad, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    /* Assigned tuple size mismatch. */
    memcpy(bad, assigned, sizeof (assigned));
    bad[4] ^= 0x1000;
    CHECK(parse(reg, 45, bad, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));

    /* Foreign BDF in one assigned tuple and one reg tuple. */
    memcpy(bad, assigned, sizeof (assigned));
    bad[0] ^= (1U << 16);
    CHECK(parse(reg, 45, bad, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    reg[5] ^= (1U << 16);
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    /* Reserved phys.hi bits are not silently accepted as address flags. */
    reg[5] |= (1U << 28);
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    assigned[5] |= (1U << 28);
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    assigned[0] ^= ADLN_PCI_RELOC_MASK;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));

    /* Config identity tuples cannot carry resource-only attributes. */
    fixture(reg, assigned, windows, &bdf);
    reg[0] |= ADLN_PCI_PREFETCH_MASK;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    reg[0] |= ADLN_PCI_RESERVED_MASK;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));

    /* Unknown prefetch is valid only on the explicit native rootnex edge. */
    fixture(reg, assigned, windows, &bdf);
    windows[0].prefetchable = -1;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    /* Keep the translated first BAR adjacent to the native identity BAR. */
    windows[0].cpu_start = UINT64_C(0x70000000);
    windows[1].provenance = ADLN_TRANSLATION_NATIVE_X86_ROOTNEX;
    windows[1].cpu_start = windows[1].bus_start;
    windows[1].prefetchable = -1;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_OK);
    CHECK(out.memory_bars[0].cpu.start == UINT64_C(0x70000000));
    CHECK(out.memory_bars[0].cpu.end_exclusive == UINT64_C(0x80000000));
    CHECK(out.memory_bars[1].cpu.start == UINT64_C(0x80000000));
    CHECK(out.memory_bars[1].cpu.end_exclusive == UINT64_C(0x90000000));
    CHECK(out.memory_bars[0].cpu.end_exclusive ==
        out.memory_bars[1].cpu.start); /* exact adjacency, no overlap */

    /* Duplicate reg BAR slot and a tuple in a consumed 64-bit upper slot. */
    put_tuple(&reg[45], MEM64, 0, UINT64_C(0x10000000));
    CHECK(parse(reg, 50, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EOVERLAP);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    put_tuple(&reg[45], BDFR | ADLN_PCI_MEM32_ADDR | 0x14U,
        0, 0x100000U);
    put_tuple(&assigned[20], BDFR | ADLN_PCI_MEM32_ADDR | 0x14U,
        0x50000000U, 0x100000U);
    CHECK(parse(reg, 50, assigned, 25, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EOVERLAP);
    CHECK(is_zero_inventory(&out));

    /* 32-bit BAR cannot be assigned above 4 GiB. */
    fixture(reg, assigned, windows, &bdf);
    assigned[6] = 1U;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_ERANGE);
    CHECK(is_zero_inventory(&out));

    /* A non-relocatable tuple must not consume an assigned-addresses match. */
    fixture(reg, assigned, windows, &bdf);
    reg[10] |= ADLN_PCI_RELOC_MASK;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));

    /* Wrong / absent translation provenance, ambiguity, and PA overflow. */
    fixture(reg, assigned, windows, &bdf);
    windows[0].prefetchable = 0;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_ENOTCONTAINED);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    windows[0].provenance = 99;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    windows[0].provenance = ADLN_TRANSLATION_NATIVE_X86_ROOTNEX;
    windows[0].cpu_start += ADLN_PAGE_SIZE;
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    windows[2] = windows[0];
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 3, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EOVERLAP);
    CHECK(is_zero_inventory(&out));
    fixture(reg, assigned, windows, &bdf);
    windows[0].cpu_start = UINT64_C(0xfffffff000);
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_ERANGE);
    CHECK(is_zero_inventory(&out));

    /* Independent VGA tuple indices must identify exactly three alias records. */
    fixture(reg, assigned, windows, &bdf);
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 2) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    {
        const unsigned int bad_vga[3] = { 5, 6, 4 };
        CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
            0x05, 0x10, 1, 1, bad_vga, 3) == ADLN_EINVAL);
        CHECK(is_zero_inventory(&out));
    }
    {
        const unsigned int duplicate_vga[3] = { 5, 6, 6 };
        CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
            0x05, 0x10, 1, 1, duplicate_vga, 3) == ADLN_EOVERLAP);
        CHECK(is_zero_inventory(&out));
    }

    /* Alias ranges use PCI alias constraints, not standard BAR power-of-two rules. */
    fixture(reg, assigned, windows, &bdf);
    reg[25 + 2] = 0x10000U; /* legacy VGA I/O range extends beyond 64 KiB */
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_ERANGE);
    CHECK(is_zero_inventory(&out));

    /* ROM is a separate resource class and may not be duplicated. */
    fixture(reg, assigned, windows, &bdf);
    put_tuple(&reg[20], ROM32 | ADLN_PCI_RELOC_MASK,
        UINT64_C(0xc0000000), UINT64_C(0x20000));
    put_tuple(&reg[45], ROM32 | ADLN_PCI_RELOC_MASK,
        UINT64_C(0xd0000000), UINT64_C(0x20000));
    CHECK(parse(reg, 50, assigned, 15, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));

    /* ROM and generic alias expected counts are independent acceptance inputs. */
    fixture(reg, assigned, windows, &bdf);
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 0, 1, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 0, vga_rnumbers, 3) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
    CHECK(parse(reg, 45, assigned, 20, &bdf, windows, 2, &out,
        0x05, 0x10, 1, 1, NULL, 0) == ADLN_EINVAL);
    CHECK(is_zero_inventory(&out));
}

int
main(void)
{
    successful_inventory();
    negative_regressions();
    (void)printf("PCI reg/assigned-addresses synthetic checks: %u, failures: %u\n",
        checks, failures);
    return (failures != 0);
}
