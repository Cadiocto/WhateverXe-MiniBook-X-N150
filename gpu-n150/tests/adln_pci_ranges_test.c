#include "adln_pci_ranges.h"
#include <stdio.h>
#include <string.h>

static unsigned int checks, failures;
#define CHECK(x) do { \
    ++checks; \
    if (!(x)) { \
        ++failures; \
        (void)fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); \
    } \
} while (0)

static void
host_range(uint32_t *p, uint32_t space, uint64_t child,
    uint64_t parent, uint64_t size)
{
    p[0] = space | ADLN_PCI_RELOC_MASK;
    p[1] = (uint32_t)(child >> 32);
    p[2] = (uint32_t)child;
    p[3] = (uint32_t)(parent >> 32);
    p[4] = (uint32_t)parent;
    p[5] = (uint32_t)(size >> 32);
    p[6] = (uint32_t)size;
}

static void
bridge_range(uint32_t *p, uint32_t space, uint64_t child,
    uint64_t parent, uint64_t size)
{
    p[0] = space | ADLN_PCI_RELOC_MASK;
    p[1] = (uint32_t)(child >> 32);
    p[2] = (uint32_t)child;
    p[3] = space | ADLN_PCI_RELOC_MASK;
    p[4] = (uint32_t)(parent >> 32);
    p[5] = (uint32_t)parent;
    p[6] = (uint32_t)(size >> 32);
    p[7] = (uint32_t)size;
}

static int
zero_ranges(const struct adln_pci_nexus_range *r, size_t n)
{
    const unsigned char *p = (const unsigned char *)r;
    size_t i;
    for (i = 0; i < n * sizeof (*r); ++i)
        if (p[i] != 0)
            return (0);
    return (1);
}

static int
zero_windows(const struct adln_nexus_window *r, size_t n)
{
    const unsigned char *p = (const unsigned char *)r;
    size_t i;
    for (i = 0; i < n * sizeof (*r); ++i)
        if (p[i] != 0)
            return (0);
    return (1);
}

static void
hostbridge_and_rootnex(void)
{
    uint32_t cells[14];
    struct adln_pci_nexus_range parsed[4];
    struct adln_pci_nexus_range identity;
    struct adln_pci_nexus_layer layer;
    struct adln_nexus_window windows[4];
    size_t count = 99, nwindows = 99;

    host_range(&cells[0], ADLN_PCI_MEM32_ADDR,
        UINT64_C(0x80000000), UINT64_C(0x90000000), UINT64_C(0x10000000));
    CHECK(adln_pci_ranges_parse(cells, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, parsed, 4, &count) == ADLN_OK);
    CHECK(count == 1);
    CHECK(parsed[0].child_space == ADLN_PCI_MEM32_ADDR);
    CHECK(parsed[0].parent_is_cpu == 1);
    CHECK(parsed[0].provenance == ADLN_TRANSLATION_RANGES);
    CHECK(parsed[0].child_bus_start == UINT64_C(0x80000000));
    CHECK(parsed[0].parent_address == UINT64_C(0x90000000));
    layer = (struct adln_pci_nexus_layer){ parsed, count };
    CHECK(adln_pci_nexus_compose(&layer, 1, UINT64_C(1) << 40,
        windows, 4, &nwindows) == ADLN_OK);
    CHECK(nwindows == 1);
    CHECK(windows[0].bus_start == UINT64_C(0x80000000));
    CHECK(windows[0].cpu_start == UINT64_C(0x90000000));
    CHECK(windows[0].provenance == ADLN_TRANSLATION_RANGES);
    CHECK(windows[0].prefetchable == 0);

    CHECK(adln_pci_native_x86_rootnex_identity(ADLN_PCI_MEM32_ADDR,
        UINT64_C(0x80000000), UINT64_C(0x10000000),
        UINT64_C(1) << 40, 0, &identity) == ADLN_EINVAL);
    CHECK(adln_pci_native_x86_rootnex_identity(ADLN_PCI_MEM32_ADDR,
        UINT64_C(0x80000000), UINT64_C(0x10000000),
        UINT64_C(1) << 40, 1, &identity) == ADLN_OK);
    layer = (struct adln_pci_nexus_layer){ &identity, 1 };
    CHECK(adln_pci_nexus_compose(&layer, 1, UINT64_C(1) << 40,
        windows, 4, &nwindows) == ADLN_OK);
    CHECK(windows[0].bus_start == windows[0].cpu_start);
    CHECK(windows[0].provenance == ADLN_TRANSLATION_NATIVE_X86_ROOTNEX);
}

static void
bridge_chain(void)
{
    uint32_t bridge_cells[8], root_cells[7];
    struct adln_pci_nexus_range bridge[2], root[2];
    struct adln_pci_nexus_layer layers[2];
    struct adln_nexus_window out[2];
    size_t nb = 0, nr = 0, no = 0;

    bridge_range(bridge_cells, ADLN_PCI_MEM64_ADDR,
        UINT64_C(0x100000000), UINT64_C(0x300000000),
        UINT64_C(0x10000000));
    CHECK(adln_pci_ranges_parse(bridge_cells, 8,
        ADLN_PCI_RANGES_PARENT_PCI, 3, UINT64_C(1) << 40,
        bridge, 2, &nb) == ADLN_OK);
    CHECK(nb == 1 && bridge[0].parent_is_cpu == 0);
    CHECK(bridge[0].prefetchable == 0);
    /* Both child and parent tuples must agree on prefetchability. */
    bridge_cells[0] |= ADLN_PCI_PREFETCH_MASK;
    CHECK(adln_pci_ranges_parse(bridge_cells, 8,
        ADLN_PCI_RANGES_PARENT_PCI, 3, UINT64_C(1) << 40,
        bridge, 2, &nb) == ADLN_EINVAL);
    bridge_cells[0] &= ~ADLN_PCI_PREFETCH_MASK;
    bridge_cells[3] |= (1U << 28);
    CHECK(adln_pci_ranges_parse(bridge_cells, 8,
        ADLN_PCI_RANGES_PARENT_PCI, 3, UINT64_C(1) << 40,
        bridge, 2, &nb) == ADLN_EINVAL);
    bridge_cells[3] &= ~(1U << 28);
    bridge_cells[0] |= ADLN_PCI_PREFETCH_MASK;
    bridge_cells[3] |= ADLN_PCI_PREFETCH_MASK;
    CHECK(adln_pci_ranges_parse(bridge_cells, 8,
        ADLN_PCI_RANGES_PARENT_PCI, 3, UINT64_C(1) << 40,
        bridge, 2, &nb) == ADLN_OK);
    CHECK(bridge[0].prefetchable == 1);
    host_range(root_cells, ADLN_PCI_MEM64_ADDR,
        UINT64_C(0x300000000), UINT64_C(0x90000000),
        UINT64_C(0x10000000));
    CHECK(adln_pci_ranges_parse(root_cells, 7,
        ADLN_PCI_RANGES_PARENT_CPU, 2, UINT64_C(1) << 40,
        root, 2, &nr) == ADLN_OK);
    layers[0] = (struct adln_pci_nexus_layer){ bridge, nb };
    layers[1] = (struct adln_pci_nexus_layer){ root, nr };
    CHECK(adln_pci_nexus_compose(layers, 2, UINT64_C(1) << 40,
        out, 2, &no) == ADLN_ENOTCONTAINED);
    CHECK(no == 0 && zero_windows(out, 2));
    root_cells[0] |= ADLN_PCI_PREFETCH_MASK;
    CHECK(adln_pci_ranges_parse(root_cells, 7,
        ADLN_PCI_RANGES_PARENT_CPU, 2, UINT64_C(1) << 40,
        root, 2, &nr) == ADLN_OK);
    layers[1] = (struct adln_pci_nexus_layer){ root, nr };
    CHECK(adln_pci_nexus_compose(layers, 2, UINT64_C(1) << 40,
        out, 2, &no) == ADLN_OK);
    CHECK(no == 1);
    CHECK(out[0].address_space == ADLN_PCI_MEM64_ADDR);
    CHECK(out[0].bus_start == UINT64_C(0x100000000));
    CHECK(out[0].cpu_start == UINT64_C(0x90000000));
    CHECK(out[0].size == UINT64_C(0x10000000));
    CHECK(out[0].provenance == ADLN_TRANSLATION_RANGES);
    CHECK(out[0].prefetchable == 1);
}

static void
io_and_invalid_inputs(void)
{
    uint32_t io[7], invalid[14];
    struct adln_pci_nexus_range ranges[4];
    size_t count;
    struct adln_nexus_window out[4];
    struct adln_pci_nexus_layer layer;
    size_t nw;

    host_range(io, ADLN_PCI_IO_ADDR, 0, 0x1000, 0x1000);
    CHECK(adln_pci_ranges_parse(io, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_OK);
    CHECK(count == 1 && ranges[0].parent_is_cpu == 0);
    CHECK(ranges[0].parent_space == ADLN_NEXUS_PARENT_IOPORT);
    layer = (struct adln_pci_nexus_layer){ ranges, count };
    CHECK(adln_pci_nexus_compose(&layer, 1, UINT64_C(1) << 40,
        out, 4, &nw) == ADLN_ENOTCONTAINED);
    CHECK(zero_windows(out, 4));

    memcpy(invalid, io, sizeof (io));
    CHECK(adln_pci_ranges_parse(invalid, 6, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);
    CHECK(count == 0 && zero_ranges(ranges, 4));
    CHECK(adln_pci_ranges_parse(io, 7, ADLN_PCI_RANGES_PARENT_CPU, 3,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);
    CHECK(adln_pci_ranges_parse(io, 7, ADLN_PCI_RANGES_PARENT_PCI, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);
    CHECK(adln_pci_ranges_parse(io, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, NULL, 4, &count) == ADLN_EINVAL);
    CHECK(adln_pci_ranges_parse(io, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 0, &count) == ADLN_EINVAL);
    memset(ranges, 0xa5, sizeof (ranges));
    CHECK(adln_pci_ranges_parse(io, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, (size_t)-1, &count) == ADLN_EINVAL);
    CHECK(((unsigned char *)ranges)[0] == 0xa5); /* oversized capacity untouched */
    CHECK(adln_pci_ranges_parse(NULL, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);

    /* Reserved phys.hi bits and I/O prefetch are invalid. */
    memcpy(invalid, io, sizeof (io));
    invalid[0] |= (1U << 28);
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);
    memcpy(invalid, io, sizeof (io));
    invalid[0] |= ADLN_PCI_PREFETCH_MASK;
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);

    /* Invalid child address-space selector and nonzero BDF/register cells. */
    memcpy(invalid, io, sizeof (io));
    invalid[0] = ADLN_PCI_CONFIG_ADDR | ADLN_PCI_RELOC_MASK;
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);
    memcpy(invalid, io, sizeof (io));
    invalid[0] |= (1U << 16);
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EINVAL);

    /* Zero size, overflow, unaligned memory and PA limit violations. */
    memcpy(invalid, io, sizeof (io));
    invalid[6] = 0;
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EEMPTY);
    host_range(invalid, ADLN_PCI_MEM32_ADDR,
        UINT64_C(0xfffff000), UINT64_C(0x80000000), 0x2000);
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_ERANGE);
    host_range(invalid, ADLN_PCI_MEM32_ADDR,
        UINT64_C(0x80000001), UINT64_C(0x90000001), 0x1000);
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EALIGN);
    host_range(invalid, ADLN_PCI_MEM64_ADDR,
        UINT64_C(0x100000000), UINT64_C(0x1000000000), 0x1000);
    CHECK(adln_pci_ranges_parse(invalid, 7, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 36, ranges, 4, &count) == ADLN_ERANGE);

    /* Overlapping child ranges at one nexus are ambiguous. */
    host_range(&invalid[0], ADLN_PCI_MEM32_ADDR, 0x80000000U, 0x90000000U, 0x200000U);
    host_range(&invalid[7], ADLN_PCI_MEM32_ADDR, 0x80100000U, 0x91000000U, 0x200000U);
    CHECK(adln_pci_ranges_parse(invalid, 14, ADLN_PCI_RANGES_PARENT_CPU, 2,
        UINT64_C(1) << 40, ranges, 4, &count) == ADLN_EOVERLAP);
}

static void
composition_failures(void)
{
    uint32_t bridge_cells[8], root_cells[7];
    struct adln_pci_nexus_range bridge[2], root[2];
    struct adln_pci_nexus_layer layers[2];
    struct adln_nexus_window out[2];
    size_t nb = 0, nr = 0, no = 0;

    bridge_range(bridge_cells, ADLN_PCI_MEM64_ADDR,
        UINT64_C(0x100000000), UINT64_C(0x300000000),
        UINT64_C(0x10000000));
    CHECK(adln_pci_ranges_parse(bridge_cells, 8,
        ADLN_PCI_RANGES_PARENT_PCI, 3, UINT64_C(1) << 40,
        bridge, 2, &nb) == ADLN_OK);
    host_range(root_cells, ADLN_PCI_MEM64_ADDR,
        UINT64_C(0x400000000), UINT64_C(0x90000000),
        UINT64_C(0x10000000));
    CHECK(adln_pci_ranges_parse(root_cells, 7,
        ADLN_PCI_RANGES_PARENT_CPU, 2, UINT64_C(1) << 40,
        root, 2, &nr) == ADLN_OK);
    layers[0] = (struct adln_pci_nexus_layer){ bridge, nb };
    layers[1] = (struct adln_pci_nexus_layer){ root, nr };
    memset(out, 0xa5, sizeof (out));
    CHECK(adln_pci_nexus_compose(layers, 2, UINT64_C(1) << 40,
        out, 2, &no) == ADLN_ENOTCONTAINED);
    CHECK(no == 0 && zero_windows(out, 2));

    /* Ambiguous parent ranges must not be resolved by selecting the first. */
    host_range(root_cells, ADLN_PCI_MEM64_ADDR,
        UINT64_C(0x300000000), UINT64_C(0x90000000),
        UINT64_C(0x20000000));
    {
        uint32_t root2[14];
        struct adln_pci_nexus_range roots[2];
        struct adln_pci_nexus_layer ambiguous[2];
        size_t nroot = 0;
        memcpy(&root2[0], root_cells, 7 * sizeof (uint32_t));
        host_range(&root2[7], ADLN_PCI_MEM64_ADDR,
            UINT64_C(0x300000000), UINT64_C(0xa0000000),
            UINT64_C(0x20000000));
        CHECK(adln_pci_ranges_parse(root2, 14, ADLN_PCI_RANGES_PARENT_CPU, 2,
            UINT64_C(1) << 40, roots, 2, &nroot) == ADLN_EOVERLAP);
        ambiguous[0] = (struct adln_pci_nexus_layer){ bridge, nb };
        ambiguous[1] = (struct adln_pci_nexus_layer){ roots, 0 };
        CHECK(adln_pci_nexus_compose(ambiguous, 2, UINT64_C(1) << 40,
            out, 2, &no) == ADLN_EINVAL);
    }

    CHECK(adln_pci_nexus_compose(NULL, 1, UINT64_C(1) << 40,
        out, 2, &no) == ADLN_EINVAL);
    CHECK(adln_pci_nexus_compose(layers, 0, UINT64_C(1) << 40,
        out, 2, &no) == ADLN_EINVAL);
    memset(out, 0xa5, sizeof (out));
    CHECK(adln_pci_nexus_compose(layers, 1, UINT64_C(1) << 40,
        out, (size_t)-1, &no) == ADLN_EINVAL);
    CHECK(((unsigned char *)out)[0] == 0xa5);
    CHECK(adln_pci_native_x86_rootnex_identity(ADLN_PCI_IO_ADDR,
        0x3000, 0x1000, UINT64_C(1) << 40, 1, &bridge[0]) == ADLN_EINVAL);
    CHECK(adln_pci_native_x86_rootnex_identity(ADLN_PCI_MEM32_ADDR,
        UINT64_C(0xfffff000), 0x2000, UINT64_C(1) << 40, 1,
        &bridge[0]) == ADLN_ERANGE);
}

/* A native final edge does not make an upstream bridge transparent. */
static void
translation_provenance(void)
{
    const uint64_t limit = UINT64_C(1) << 40;
    const uint64_t base = UINT64_C(0x300000000);
    const uint64_t size = UINT64_C(0x10000000);
    struct adln_pci_nexus_range bridge[1], root[2];
    struct adln_pci_nexus_layer layers[2] = { {bridge, 1}, {root, 1} };
    struct adln_nexus_window out[1];
    size_t n;
    uint32_t cells[8];
    const uint32_t mem = ADLN_PCI_MEM64_ADDR;

    CHECK(adln_pci_native_x86_rootnex_identity(mem, base, size,
        limit, -1, root) == ADLN_EINVAL);
    CHECK(adln_pci_native_x86_rootnex_identity(mem, base, size,
        limit + 1, 1, root) == ADLN_EINVAL);
    CHECK(adln_pci_native_x86_rootnex_identity(mem, base, size,
        limit, 1, root) == ADLN_OK);
    bridge_range(cells, mem, base / 2, base, size);
    CHECK(adln_pci_ranges_parse(cells, 8, ADLN_PCI_RANGES_PARENT_PCI,
        3, limit, bridge, 1, &n) == ADLN_OK);
    CHECK(adln_pci_nexus_compose(layers, 2, limit, out, 1, &n) == ADLN_OK);
    CHECK(n == 1 && out->bus_start == base / 2 && out->cpu_start == base &&
        out->provenance == ADLN_TRANSLATION_RANGES && out->prefetchable == 0);

    root[1] = root[0];
    root[1].size /= 2;
    layers[1].count = 2;
    CHECK(adln_pci_nexus_compose(layers, 2, limit, out, 1, &n) == ADLN_EOVERLAP);
    CHECK(n == 0 && zero_windows(out, 1));
    layers[1].count = 1;
    root->parent_address += ADLN_PAGE_SIZE;
    CHECK(adln_pci_nexus_compose(layers + 1, 1, limit, out, 1, &n) == ADLN_EINVAL);
    CHECK(n == 0 && zero_windows(out, 1));
}

int
main(void)
{
    hostbridge_and_rootnex();
    bridge_chain();
    io_and_invalid_inputs();
    composition_failures();
    translation_provenance();
    (void)printf("PCI ranges/nexus translation synthetic checks: %u, failures: %u\n",
        checks, failures);
    return (failures != 0);
}
