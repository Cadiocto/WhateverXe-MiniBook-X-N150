/* Offline replay only. The limits below are test inputs, never a CPUID result. */
#include "adln_pci_ranges.h"
#include "fixtures/adln-npe-properties.h"
#include <stdio.h>
#include <string.h>

static unsigned checks, failures;
#define CHECK(x) do { ++checks; if (!(x)) { \
    (void)fprintf(stderr, "%u: %s\n", __LINE__, #x); ++failures; \
} } while (0)
#define N(a) (sizeof (a) / sizeof ((a)[0]))
static uint32_t reg[35], assigned[30], ranges[56];
static struct adln_oi_npe_input in;
static struct adln_pci_resource_inventory out;
static const unsigned char zeros[sizeof (out)] = { 0 };

static void
reset(void)
{
    (void)memcpy(reg, capture_regs, sizeof (reg));
    (void)memcpy(assigned, capture_assigned, sizeof (assigned));
    (void)memcpy(ranges, capture_ranges, sizeof (ranges));
    in = (struct adln_oi_npe_input) {
        { 0, 2, 0 }, 0x8086, 0x46d4, 0x030000, 1, reg, assigned, ranges,
        N(reg), N(assigned), N(ranges), UINT64_C(1) << 44
    };
}

static void
reject(void)
{
    (void)memset(&out, 0x5a, sizeof (out));
    CHECK(adln_oi_npe_resources(&in, &out) != ADLN_OK);
    CHECK(memcmp(&out, zeros, sizeof (out)) == 0);
    reset();
}

static void
swap(uint32_t *a, uint32_t *b, size_t count)
{
    size_t i;
    for (i = 0; i < count; ++i) {
        uint32_t x = a[i];
        a[i] = b[i];
        b[i] = x;
    }
}

int
main(void)
{
    struct adln_pci_nexus_range generic[8];
    size_t count, i;
    const unsigned int vga[3] = { 4, 5, 6 };
    const struct adln_nexus_window w[2] = {
        { ADLN_PCI_MEM64_ADDR, ADLN_TRANSLATION_RANGES,
            UINT64_C(0x4000000000), UINT64_C(0x4000000000),
            UINT64_C(0x4000000000), 0 },
        { ADLN_PCI_MEM64_ADDR, ADLN_TRANSLATION_RANGES,
            UINT64_C(0x4000000000), UINT64_C(0x4000000000), 0x10000000, 1 }
    };
    CHECK(N(capture_regs) == N(reg) && N(capture_assigned) == N(assigned) &&
        N(capture_ranges) == N(ranges));
    reset();
    /* The old generic/synthetic APIs must retain their original contract. */
    CHECK(adln_pci_ranges_parse(ranges, 56, ADLN_PCI_RANGES_PARENT_CPU, 2,
        in.limit, generic, 8, &count) == ADLN_EOVERLAP && count == 0);
    CHECK(adln_pci_resources_parse(reg, 35, assigned, 30, in.vendor,
        in.device, &in.bdf, 5, 16, 0, 0, vga, 3, w, 2, in.limit,
        &out) == ADLN_EINVAL);
    CHECK(adln_oi_npe_resources(&in, &out) == ADLN_OK);
    CHECK(out.record_count == 7 && out.records[0].size == 0);
    CHECK(out.memory_count == 2 && out.memory_slot_mask == 5);
    CHECK(out.io_slot_mask == 16 && out.consumed_upper_slot_mask == 10);
    CHECK(out.legacy_vga_count == 3 && !out.alias_count && !out.rom_count);
    CHECK(out.memory_rnumber[0] == 1 && out.memory_rnumber[2] == 2 &&
        out.io_rnumber[4] == 3);
    CHECK(out.records[1].is_64bit && out.records[2].is_64bit);
    CHECK(!out.records[1].prefetchable && out.records[2].prefetchable);
    CHECK(out.records[1].cpu_start == UINT64_C(0x6000000000));
    CHECK(out.records[1].cpu_end_exclusive == UINT64_C(0x6001000000));
    CHECK(out.records[2].cpu_start == UINT64_C(0x4000000000));
    CHECK(out.records[2].cpu_end_exclusive == UINT64_C(0x4010000000));
    CHECK(out.records[3].kind == ADLN_PCI_RESOURCE_IO &&
        out.records[3].bus_start == 0x3000 && out.records[3].size == 0x40);
    CHECK(!memcmp(reg, capture_regs, sizeof (reg)) &&
        !memcmp(assigned, capture_assigned, sizeof (assigned)) &&
        !memcmp(ranges, capture_ranges, sizeof (ranges)));
    /* The top of the large window is exactly 2^39. This is a lower bound. */
    for (i = 32; i <= 52; ++i) {
        in.limit = UINT64_C(1) << i;
        if (i < 39)
            reject();
        else
            CHECK(adln_oi_npe_resources(&in, &out) == ADLN_OK);
    }
    reset();
    swap(reg + 5, reg + 15, 5);
    swap(assigned, assigned + 25, 5);
    swap(ranges + 42, ranges + 49, 7);
    CHECK(adln_oi_npe_resources(&in, &out) == ADLN_OK);
    CHECK(out.memory_rnumber[0] == 3 && out.io_rnumber[4] == 1);
    /* Bases must be parsed, not copied from the old capture. */
    assigned[26] = 0x61;
    CHECK(adln_oi_npe_resources(&in, &out) == ADLN_OK &&
        out.records[3].cpu_start == UINT64_C(0x6100000000));
    reset();
    CHECK(adln_oi_npe_resources(NULL, &out) == ADLN_EINVAL);
    CHECK(adln_oi_npe_resources(&in, NULL) == ADLN_EINVAL);
    in.direct_native_npe = 0; reject();
    in.direct_native_npe = 2; reject();
    in.class_code = 0x030200; reject();
    in.bdf.function = 1; reject();
    in.bdf.bus = 1; reject();
    in.bdf.device = 1; reject();
    in.vendor = 0xffff; reject();
    in.device = 0x46d3; reject();
    in.limit = 0; reject();
    in.limit++; reject();
    in.reg = NULL; reject();
    in.ranges = NULL; reject();
    in.assigned = NULL; reject();
    for (i = 0; i < 35; ++i) { in.reg_cells = i; reject(); }
    for (i = 0; i < 30; ++i) { in.assigned_cells = i; reject(); }
    for (i = 0; i < 56; ++i) { in.ranges_cells = i; reject(); }
    in.ranges_cells = 119; reject();
    reg[0] ^= 0x800; reject();
    reg[4] = 4096; reject();
    reg[5] |= ADLN_PCI_RELOC_MASK; reject();
    reg[6] = 1; reject();
    reg[10] ^= ADLN_PCI_PREFETCH_MASK; reject();
    reg[15] = reg[5]; reject();
    for (i = 0; i < 15; ++i) {
        reg[20 + i] ^= 1; reject();
        assigned[15 + i] ^= 1; reject();
    }
    (void)memcpy(assigned + 15, assigned + 20, 5 * sizeof (*assigned));
    reject();
    assigned[0] ^= ADLN_PCI_RELOC_MASK; reject();
    assigned[0] ^= 0x100; reject();
    assigned[0] = assigned[5]; reject();
    assigned[4]--; reject();
    assigned[1] = 0; reject();
    assigned[1] = 0x40; reject();
    assigned[1] = 0x81; reject();
    assigned[6]++; reject();
    assigned[12] = 0x3c0; reject();
    assigned[12] = 0xcc0; reject();
    assigned[12] = 0x10000; reject();
    ranges[42] ^= ADLN_PCI_RELOC_MASK; reject();
    ranges[42] ^= ADLN_PCI_PREFETCH_MASK; reject();
    ranges[49] ^= ADLN_PCI_PREFETCH_MASK; reject();
    ranges[45]++; reject();
    ranges[52]++; reject();
    ranges[54] = 0x40; reject();
    ranges[54] = 0x40; ranges[55] = 0; reject();
    ranges[49] |= 1; reject();
    ranges[47] = 0; reject();
    ranges[47] = UINT32_MAX; reject();
    ranges[42] ^= ADLN_PCI_ALIAS_MASK; reject();
    ranges[7] |= ADLN_PCI_PREFETCH_MASK; reject();
    ranges[7 + 2] = ranges[7 + 4] = 0; reject();
    ranges[7 + 6] = 0x100; reject();
    (void)printf("OI npe 46D4 archived properties: %u checks, %u failures\n",
        checks, failures);
    return (failures != 0);
}
