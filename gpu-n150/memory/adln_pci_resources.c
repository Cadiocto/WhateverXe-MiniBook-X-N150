#include "adln_pci_resources.h"
#if defined(_KERNEL) && defined(__illumos__)
#include <sys/systm.h>
#else
#include <string.h>
#endif

#define ADLN_INTEL_VENDOR 0x8086U
#define ADLN_ADLN_DEVICE  0x46d4U
#define ADLN_BAR_SLOTS 6U
#define ADLN_MAX_ASSIGNED ADLN_PCI_MAX_REGS
#define ADLN_ADDR32_LIMIT (UINT64_C(1) << 32)

static uint64_t
cells_u64(uint32_t hi, uint32_t lo)
{
    return (((uint64_t)hi) << 32) | (uint64_t)lo;
}

static int
add_u64(uint64_t a, uint64_t b, uint64_t *out)
{
    if (out == NULL || b > UINT64_MAX - a)
        return (ADLN_EOVERFLOW);
    *out = a + b;
    return (ADLN_OK);
}

static int
power_of_two(uint64_t n)
{
    return (n != 0 && (n & (n - 1)) == 0);
}

static int
bdf_matches(uint32_t hi, const struct adln_pci_bdf *bdf)
{
    unsigned int bus = (hi >> 16) & 0xffU;
    unsigned int dev = (hi >> 11) & 0x1fU;
    unsigned int fn = (hi >> 8) & 0x07U;

    return (bus == bdf->bus && dev == bdf->device && fn == bdf->function);
}

static int
translation_validate(const struct adln_nexus_window *w, uint64_t pa_limit)
{
    uint64_t bus_end, cpu_end;

    if (w->size == 0)
        return (ADLN_EEMPTY);
    if (w->prefetchable != -1 && w->prefetchable != 0 &&
        w->prefetchable != 1)
        return (ADLN_EINVAL);
    if (w->address_space != ADLN_PCI_MEM32_ADDR &&
        w->address_space != ADLN_PCI_MEM64_ADDR)
        return (ADLN_EINVAL);
    if (w->provenance != ADLN_TRANSLATION_RANGES &&
        w->provenance != ADLN_TRANSLATION_NATIVE_X86_ROOTNEX)
        return (ADLN_EINVAL);
    if (w->prefetchable == -1 &&
        w->provenance != ADLN_TRANSLATION_NATIVE_X86_ROOTNEX)
        return (ADLN_EINVAL);
    if (add_u64(w->bus_start, w->size, &bus_end) != ADLN_OK ||
        add_u64(w->cpu_start, w->size, &cpu_end) != ADLN_OK)
        return (ADLN_EOVERFLOW);
    if (cpu_end > pa_limit)
        return (ADLN_ERANGE);
    if (((w->bus_start | w->cpu_start | w->size) &
        (ADLN_PAGE_SIZE - 1)) != 0)
        return (ADLN_EALIGN);
    if (w->address_space == ADLN_PCI_MEM32_ADDR &&
        bus_end > (UINT64_C(1) << 32))
        return (ADLN_ERANGE);
    /* Identity is accepted only when the caller identifies the exact,
     * source-proven native x86 rootnex translation path. */
    if (w->provenance == ADLN_TRANSLATION_NATIVE_X86_ROOTNEX &&
        w->bus_start != w->cpu_start)
        return (ADLN_EINVAL);
    (void)bus_end;
    return (ADLN_OK);
}

static int
translate_memory(const struct adln_nexus_window *windows, size_t nwin,
    uint32_t space, int prefetchable, uint64_t bus_start, uint64_t size,
    uint64_t pa_limit, uint64_t *cpu_start, uint64_t *cpu_end)
{
    uint64_t bus_end, offset, start, end;
    size_t i, matches = 0;
    int error;

    if (cpu_start == NULL || cpu_end == NULL || size == 0)
        return (ADLN_EINVAL);
    if (((bus_start | size) & (ADLN_PAGE_SIZE - 1)) != 0)
        return (ADLN_EALIGN);
    error = add_u64(bus_start, size, &bus_end);
    if (error != ADLN_OK)
        return (error);
    for (i = 0; i < nwin; ++i) {
        uint64_t window_end;
        error = translation_validate(&windows[i], pa_limit);
        if (error != ADLN_OK)
            return (error);
        if (windows[i].address_space != space ||
            (windows[i].prefetchable != -1 &&
            windows[i].prefetchable != prefetchable))
            continue;
        error = add_u64(windows[i].bus_start, windows[i].size, &window_end);
        if (error != ADLN_OK)
            return (error);
        if (bus_start < window_end && windows[i].bus_start < bus_end) {
            if (bus_start < windows[i].bus_start || bus_end > window_end)
                return (ADLN_EOVERLAP); /* range straddles a translation boundary */
        } else {
            continue;
        }
        offset = bus_start - windows[i].bus_start;
        error = add_u64(windows[i].cpu_start, offset, &start);
        if (error != ADLN_OK)
            return (error);
        error = add_u64(start, size, &end);
        if (error != ADLN_OK)
            return (error);
        if (end > pa_limit)
            return (ADLN_ERANGE);
        *cpu_start = start;
        *cpu_end = end;
        ++matches;
    }
    if (matches == 0)
        return (ADLN_ENOTCONTAINED);
    if (matches != 1)
        return (ADLN_EOVERLAP);
    return (ADLN_OK);
}

static int
assigned_match(const uint32_t *assigned, size_t assigned_count,
    uint32_t reg_hi, size_t *match_index)
{
    uint32_t key = reg_hi & ADLN_PCI_BDFR_MASK;
    size_t i, found = 0;

    for (i = 0; i < assigned_count; ++i) {
        const uint32_t *a = assigned + i * ADLN_PCI_REGSPEC_CELLS;
        if ((a[0] & ADLN_PCI_BDFR_MASK) == key) {
            *match_index = i;
            ++found;
        }
    }
    if (found > 1)
        return (ADLN_EOVERLAP);
    return (found == 1 ? ADLN_OK : ADLN_ENOTCONTAINED);
}

static int
append_record(struct adln_pci_resource_inventory *out,
    const struct adln_pci_resource_record *record)
{
    if (out->record_count >= ADLN_PCI_MAX_REGS)
        return (ADLN_ERANGE);
    out->records[out->record_count++] = *record;
    return (ADLN_OK);
}

static int
adln_pci_resources_parse_internal(const uint32_t *reg_cells, size_t reg_cell_count,
    const uint32_t *assigned_cells, size_t assigned_cell_count,
    uint16_t vendor, uint16_t device, const struct adln_pci_bdf *bdf,
    uint8_t expected_memory_mask, uint8_t expected_io_mask,
    size_t expected_rom_count, size_t expected_alias_count,
    const unsigned int *legacy_vga_rnumbers, size_t legacy_vga_count,
    const struct adln_nexus_window *windows, size_t window_count,
    uint64_t pa_limit, int native_npe, struct adln_pci_resource_inventory *out)
{
    uint8_t consumed = 0, memory_mask = 0, io_mask = 0;
    uint8_t occupied = 0;
    uint8_t assigned_used[ADLN_MAX_ASSIGNED] = { 0 };
    uint8_t vga_used[ADLN_PCI_HARDDEC_VGA] = { 0 };
    size_t reg_count, assigned_count, i, j;
    int error;

    if (out == NULL)
        return (ADLN_EINVAL);
    (void)memset(out, 0, sizeof (*out));
    if (reg_cells == NULL || bdf == NULL || reg_cell_count == 0 ||
        reg_cell_count % ADLN_PCI_REGSPEC_CELLS != 0 ||
        reg_cell_count / ADLN_PCI_REGSPEC_CELLS > ADLN_PCI_MAX_REGS ||
        (assigned_cell_count != 0 && assigned_cells == NULL) ||
        assigned_cell_count % ADLN_PCI_REGSPEC_CELLS != 0 ||
        assigned_cell_count / ADLN_PCI_REGSPEC_CELLS > ADLN_MAX_ASSIGNED ||
        (window_count != 0 && windows == NULL) ||
        window_count > ADLN_PCI_MAX_TRANSLATIONS ||
        vendor != ADLN_INTEL_VENDOR || device != ADLN_ADLN_DEVICE ||
        bdf->device > 31 || bdf->function > 7 ||
        pa_limit < ADLN_ADDR32_LIMIT || pa_limit > (UINT64_C(1) << 52) ||
        !power_of_two(pa_limit) ||
        (expected_memory_mask & 0xc0U) != 0 ||
        (expected_io_mask & 0xc0U) != 0 ||
        (expected_memory_mask & expected_io_mask) != 0 ||
        (legacy_vga_count != 0 && legacy_vga_count != ADLN_PCI_HARDDEC_VGA) ||
        (legacy_vga_count != 0 && legacy_vga_rnumbers == NULL) ||
        (legacy_vga_count == 0 && legacy_vga_rnumbers != NULL))
        return (ADLN_EINVAL);

    reg_count = reg_cell_count / ADLN_PCI_REGSPEC_CELLS;
    assigned_count = assigned_cell_count / ADLN_PCI_REGSPEC_CELLS;
    if (reg_count == 0)
        return (ADLN_EINVAL);
    for (i = 0; i < legacy_vga_count; ++i) {
        if (legacy_vga_rnumbers[i] == 0 || legacy_vga_rnumbers[i] >= reg_count)
            return (ADLN_EINVAL);
        for (j = 0; j < i; ++j) {
            if (legacy_vga_rnumbers[i] == legacy_vga_rnumbers[j])
                return (ADLN_EOVERLAP);
        }
    }

    /* The first reg tuple is the configuration-space identity tuple. */
    {
        const uint32_t *c = reg_cells;
        uint64_t cfg_size = cells_u64(c[3], c[4]);
        if (!bdf_matches(c[0], bdf) ||
            (c[0] & ADLN_PCI_ADDR_MASK) != ADLN_PCI_CONFIG_ADDR ||
            (c[0] & ADLN_PCI_REG_MASK) != 0 ||
            (c[0] & (ADLN_PCI_RESERVED_MASK | ADLN_PCI_ALIAS_MASK |
            ADLN_PCI_PREFETCH_MASK | ADLN_PCI_RELOC_MASK)) != 0 ||
            c[1] != 0 || c[2] != 0 ||
            (native_npe ? cfg_size != 0 : cfg_size == 0))
            return (ADLN_EINVAL);
        struct adln_pci_resource_record rec = { 0 };
        rec.kind = ADLN_PCI_RESOURCE_CONFIG;
        rec.rnumber = 0;
        rec.pci_phys_hi = c[0];
        rec.size = cfg_size;
        if (append_record(out, &rec) != ADLN_OK)
            return (ADLN_ERANGE);
    }

    /* Reject duplicate assigned-addresses keys and foreign BDFs up front. */
    for (i = 0; i < assigned_count; ++i) {
        const uint32_t *a = assigned_cells + i * ADLN_PCI_REGSPEC_CELLS;
        if (!bdf_matches(a[0], bdf) ||
            (a[0] & ADLN_PCI_ADDR_MASK) == ADLN_PCI_CONFIG_ADDR ||
            (a[0] & ADLN_PCI_RESERVED_MASK) != 0 ||
            (a[0] & ADLN_PCI_ALIAS_MASK && (a[0] & ADLN_PCI_REG_MASK) == 0))
            return (ADLN_EINVAL);
        for (j = 0; j < i; ++j) {
            const uint32_t *p = assigned_cells + j * ADLN_PCI_REGSPEC_CELLS;
            if ((p[0] & ADLN_PCI_BDFR_MASK) ==
                (a[0] & ADLN_PCI_BDFR_MASK))
                return (ADLN_EOVERLAP);
        }
    }

    for (i = 1; i < reg_count; ++i) {
        const uint32_t *r = reg_cells + i * ADLN_PCI_REGSPEC_CELLS;
        uint32_t hi = r[0], space = hi & ADLN_PCI_ADDR_MASK;
        unsigned int offset = hi & ADLN_PCI_REG_MASK;
        unsigned int slot = ADLN_BAR_SLOTS;
        uint64_t base = cells_u64(r[1], r[2]);
        uint64_t size = cells_u64(r[3], r[4]);
        uint64_t cpu = 0, cpu_end = 0;
        size_t assigned_index = 0;
        int have_assigned;
        int is_legacy_vga = 0;
        size_t vga_index;
        struct adln_pci_resource_record rec = { 0 };

        if (!bdf_matches(hi, bdf) || size == 0 ||
            (hi & ADLN_PCI_ADDR_MASK) == ADLN_PCI_CONFIG_ADDR ||
            (hi & ADLN_PCI_RESERVED_MASK) != 0)
            return (ADLN_EINVAL);
        for (vga_index = 0; vga_index < legacy_vga_count; ++vga_index) {
            if (legacy_vga_rnumbers[vga_index] == i) {
                is_legacy_vga = 1;
                vga_used[vga_index] = 1;
                break;
            }
        }
        have_assigned = assigned_match(assigned_cells, assigned_count,
            hi, &assigned_index);
        if (have_assigned == ADLN_EOVERLAP)
            return (have_assigned);
        if ((hi & ADLN_PCI_RELOC_MASK) == 0 && have_assigned != ADLN_OK)
            return (ADLN_ENOTCONTAINED);
        if ((hi & ADLN_PCI_RELOC_MASK) != 0 && have_assigned == ADLN_OK)
            return (ADLN_EINVAL);
        if (have_assigned == ADLN_OK) {
            const uint32_t *a = assigned_cells + assigned_index * ADLN_PCI_REGSPEC_CELLS;
            uint32_t compare_mask = ADLN_PCI_ADDR_MASK | ADLN_PCI_ALIAS_MASK |
                ADLN_PCI_PREFETCH_MASK | ADLN_PCI_RELOC_MASK;
            uint64_t assigned_size = cells_u64(a[3], a[4]);
            uint32_t expected = hi & compare_mask;
            if (native_npe)
                expected |= ADLN_PCI_RELOC_MASK;
            if ((a[0] & compare_mask) != expected ||
                assigned_size != size)
                return (ADLN_EINVAL);
            if (assigned_used[assigned_index] != 0)
                return (ADLN_EOVERLAP);
            assigned_used[assigned_index] = 1;
            base = cells_u64(a[1], a[2]);
        }
        if (base == 0)
            return (ADLN_EEMPTY);
        if (size > UINT64_MAX - base)
            return (ADLN_EOVERFLOW);

        rec.rnumber = (unsigned int)i;
        rec.pci_phys_hi = hi;
        rec.bus_start = base;
        rec.size = size;
        rec.prefetchable = (hi & ADLN_PCI_PREFETCH_MASK) != 0;

        /* PCI_ALIAS_B is a generic alias marker, not a VGA identifier. */
        if ((hi & ADLN_PCI_ALIAS_MASK) != 0) {
            uint64_t alias_limit;
            if (space != ADLN_PCI_IO_ADDR && space != ADLN_PCI_MEM32_ADDR)
                return (ADLN_EINVAL);
            if ((hi & ADLN_PCI_RELOC_MASK) != 0 && offset != 0)
                return (ADLN_EINVAL);
            alias_limit = (space == ADLN_PCI_IO_ADDR) ?
                (UINT64_C(1) << 16) : (UINT64_C(1) << 20);
            if (base + size > alias_limit)
                return (ADLN_ERANGE);
            if (is_legacy_vga) {
                if ((hi & ADLN_PCI_RELOC_MASK) == 0 || offset != 0 ||
                    (hi & ADLN_PCI_PREFETCH_MASK) != 0)
                    return (ADLN_EINVAL);
                rec.kind = ADLN_PCI_RESOURCE_LEGACY_VGA;
                out->legacy_vga_count++;
            } else {
                rec.kind = ADLN_PCI_RESOURCE_ALIAS;
                out->alias_count++;
            }
            error = append_record(out, &rec);
            if (error != ADLN_OK)
                return (error);
            continue;
        }
        if (is_legacy_vga)
            return (ADLN_EINVAL);
        if (!power_of_two(size) || (base & (size - 1)) != 0)
            return (ADLN_EALIGN);

        if (offset >= ADLN_PCI_BAR0_REG && offset <= ADLN_PCI_BAR5_REG &&
            ((offset - ADLN_PCI_BAR0_REG) % 4U) == 0)
            slot = (offset - ADLN_PCI_BAR0_REG) / 4U;

        if (slot < ADLN_BAR_SLOTS) {
            uint8_t bit = (uint8_t)(1U << slot);
            if ((occupied & bit) != 0 || (consumed & bit) != 0)
                return (ADLN_EOVERLAP);
            occupied |= bit;
            if (space == ADLN_PCI_IO_ADDR) {
                if ((hi & ADLN_PCI_PREFETCH_MASK) != 0 ||
                    (base + size) > ADLN_ADDR32_LIMIT)
                    return (ADLN_ERANGE);
                io_mask |= bit;
                rec.kind = ADLN_PCI_RESOURCE_IO;
                rec.bar_slot = slot;
                out->io_rnumber[slot] = (unsigned int)i;
            } else if (space == ADLN_PCI_MEM32_ADDR ||
                space == ADLN_PCI_MEM64_ADDR) {
                int is64 = (space == ADLN_PCI_MEM64_ADDR);
                if (!is64 && (base >= ADLN_ADDR32_LIMIT ||
                    size > UINT32_MAX || base + size > ADLN_ADDR32_LIMIT))
                    return (ADLN_ERANGE);
                if ((base & (ADLN_PAGE_SIZE - 1)) != 0 ||
                    (size & (ADLN_PAGE_SIZE - 1)) != 0)
                    return (ADLN_EALIGN);
                if (is64) {
                    uint8_t upper;
                    if (slot == 5)
                        return (ADLN_EINVAL);
                    upper = (uint8_t)(1U << (slot + 1U));
                    if (((occupied | consumed) & upper) != 0 ||
                        ((expected_memory_mask | expected_io_mask) & upper) != 0)
                        return (ADLN_EOVERLAP);
                    consumed |= upper;
                }
                memory_mask |= bit;
                rec.kind = ADLN_PCI_RESOURCE_MEMORY;
                rec.bar_slot = slot;
                rec.is_64bit = is64;
                error = translate_memory(windows, window_count, space,
                    rec.prefetchable, base, size, pa_limit, &cpu, &cpu_end);
                if (error != ADLN_OK)
                    return (error);
                rec.cpu_start = cpu;
                rec.cpu_end_exclusive = cpu_end;
                {
                    size_t prior;
                    for (prior = 0; prior < out->memory_count; ++prior) {
                        uint64_t prior_end = out->memory_bars[prior].cpu.end_exclusive;
                        if (cpu < prior_end &&
                            out->memory_bars[prior].cpu.start < cpu_end)
                            return (ADLN_EOVERLAP);
                    }
                }
                out->memory_bars[out->memory_count].slot = slot;
                out->memory_bars[out->memory_count].prefetchable = rec.prefetchable;
                out->memory_bars[out->memory_count].cpu.start = cpu;
                out->memory_bars[out->memory_count].cpu.size = size;
                out->memory_bars[out->memory_count].cpu.end_exclusive = cpu_end;
                out->memory_count++;
                out->memory_rnumber[slot] = (unsigned int)i;
            } else {
                return (ADLN_EINVAL);
            }
        } else if (offset == ADLN_PCI_ROM_REG) {
            if (space != ADLN_PCI_MEM32_ADDR || (hi & ADLN_PCI_PREFETCH_MASK) ||
                base >= ADLN_ADDR32_LIMIT || size > UINT32_MAX ||
                base + size > ADLN_ADDR32_LIMIT || out->rom_count != 0)
                return (ADLN_EINVAL);
            rec.kind = ADLN_PCI_RESOURCE_ROM;
            out->rom_count++;
        } else {
            return (ADLN_EINVAL);
        }
        error = append_record(out, &rec);
        if (error != ADLN_OK)
            return (error);
    }

    for (i = 0; i < assigned_count; ++i) {
        if (assigned_used[i] == 0)
            return (ADLN_ENOTCONTAINED);
    }
    for (i = 0; i < legacy_vga_count; ++i) {
        if (vga_used[i] == 0)
            return (ADLN_ENOTCONTAINED);
    }
    if (memory_mask != expected_memory_mask || io_mask != expected_io_mask ||
        out->rom_count != expected_rom_count ||
        out->alias_count != expected_alias_count ||
        out->legacy_vga_count != legacy_vga_count)
        return (ADLN_EINVAL);
    out->memory_slot_mask = memory_mask;
    out->io_slot_mask = io_mask;
    out->consumed_upper_slot_mask = consumed;
    return (ADLN_OK);
}


int
adln_pci_resources_parse(const uint32_t *reg_cells, size_t reg_cell_count,
    const uint32_t *assigned_cells, size_t assigned_cell_count,
    uint16_t vendor, uint16_t device, const struct adln_pci_bdf *bdf,
    uint8_t expected_memory_mask, uint8_t expected_io_mask,
    size_t expected_rom_count, size_t expected_alias_count,
    const unsigned int *legacy_vga_rnumbers, size_t legacy_vga_count,
    const struct adln_nexus_window *windows, size_t window_count,
    uint64_t pa_limit, struct adln_pci_resource_inventory *out)
{
    struct adln_pci_resource_inventory value;
    int error;

    if (out == NULL)
        return (ADLN_EINVAL);
    (void)memset(out, 0, sizeof (*out));
    (void)memset(&value, 0, sizeof (value));
    error = adln_pci_resources_parse_internal(reg_cells, reg_cell_count,
        assigned_cells, assigned_cell_count, vendor, device, bdf,
        expected_memory_mask, expected_io_mask, expected_rom_count,
        expected_alias_count, legacy_vga_rnumbers, legacy_vga_count,
        windows, window_count, pa_limit, 0, &value);
    if (error == ADLN_OK)
        *out = value;
    return (error);
}

/*
 * Native amd64, direct npe -> rootnex only. pci_boot.c publishes separate
 * lists for ordinary and prefetchable memory, sometimes nested. A BAR must
 * have exactly one covering window of the right class. Never infer identity
 * for a bridge, an unknown parent, a guest, or a DMA address.
 */
static int
oi_npe_windows(const uint32_t *p, size_t cells, uint64_t limit,
    struct adln_nexus_window *windows, size_t *nw, uint64_t io, uint64_t len)
{
    size_t i, j;
    unsigned int io_hits = 0;

    *nw = 0;
    if (p == NULL || cells == 0 || cells % 7 != 0 ||
        cells / 7 > ADLN_PCI_MAX_TRANSLATIONS || len == 0 ||
        io == 0 || io >= 0x10000 || len > 0x10000 - io)
        return (ADLN_EINVAL);
    for (i = 0; i < cells; i += 7) {
        const uint32_t *r = p + i;
        uint32_t space = r[0] & ADLN_PCI_ADDR_MASK;
        int pf = (r[0] & ADLN_PCI_PREFETCH_MASK) != 0;
        uint64_t start = cells_u64(r[1], r[2]);
        uint64_t size = cells_u64(r[5], r[6]);
        uint64_t end;

        if ((r[0] & ADLN_PCI_RELOC_MASK) == 0 ||
            (r[0] & (ADLN_PCI_BDFR_MASK | ADLN_PCI_RESERVED_MASK |
            ADLN_PCI_ALIAS_MASK)) != 0 ||
            cells_u64(r[3], r[4]) != start || size == 0)
            return (ADLN_EINVAL);
        if (add_u64(start, size, &end) != ADLN_OK)
            return (ADLN_EOVERFLOW);
        if (space == ADLN_PCI_IO_ADDR) {
            if (pf || end > ADLN_ADDR32_LIMIT)
                return (ADLN_ERANGE);
            if (start <= io && io + len <= end)
                ++io_hits;
        } else {
            struct adln_nexus_window *w = &windows[*nw];
            int error;
            w->address_space = space;
            w->provenance = ADLN_TRANSLATION_NATIVE_X86_ROOTNEX;
            w->bus_start = w->cpu_start = start;
            w->size = size;
            w->prefetchable = pf;
            error = translation_validate(w, limit);
            if (error != ADLN_OK)
                return (error);
            ++*nw;
        }
        for (j = 0; j < i; j += 7) {
            const uint32_t *q = p + j;
            uint32_t other = q[0] & ADLN_PCI_ADDR_MASK;
            uint64_t lo = cells_u64(q[1], q[2]);
            uint64_t hi = lo + cells_u64(q[5], q[6]); /* validated above */
            int other_pf = (q[0] & ADLN_PCI_PREFETCH_MASK) != 0;

            if ((other == ADLN_PCI_IO_ADDR) != (space == ADLN_PCI_IO_ADDR) ||
                lo >= end || start >= hi)
                continue;
            /* Only strict containment of a PF subwindow is supported. */
            if (space != other || pf == other_pf || (lo == start && hi == end) ||
                (pf ? (start < lo || end > hi) : (lo < start || hi > end)))
                return (ADLN_EOVERLAP);
        }
    }
    return (io_hits == 1 && *nw != 0 ? ADLN_OK : ADLN_ENOTCONTAINED);
}

/* Pin only the observed BAR layout. Bases, sizes and rnumbers come from
 * properties. A different layout requires independent qualification. */
int
adln_oi_npe_resources(const struct adln_oi_npe_input *in,
    struct adln_pci_resource_inventory *out)
{
    static const unsigned int vga[3] = { 4, 5, 6 };
    static const uint32_t fixed[3][5] = {
        { 0xa1001000U, 0, 0x3b0, 0, 0xc },
        { 0xa1001000U, 0, 0x3c0, 0, 0x20 },
        { 0xa2001000U, 0, 0xa0000, 0, 0x20000 }
    };
    static const uint32_t bars[3] = {
        0x03001010U, 0x43001018U, 0x01001020U
    };
    struct adln_nexus_window windows[ADLN_PCI_MAX_TRANSLATIONS];
    uint32_t normal[15];
    unsigned int fixed_seen = 0, reg_seen = 0, assigned_seen = 0;
    size_t i, j, nw = 0;
    uint64_t io = 0, io_len = 0;
    int err;

    if (out == NULL)
        return (ADLN_EINVAL);
    (void)memset(out, 0, sizeof (*out));
    if (in == NULL || in->direct_native_npe != 1 ||
        in->vendor != ADLN_INTEL_VENDOR || in->device != ADLN_ADLN_DEVICE ||
        in->class_code != 0x030000U || in->bdf.bus != 0 ||
        in->bdf.device != 2 || in->bdf.function != 0 ||
        in->reg == NULL || in->reg_cells != 35 ||
        in->assigned == NULL || in->assigned_cells != 30 ||
        !power_of_two(in->limit) || in->limit < ADLN_ADDR32_LIMIT ||
        in->limit > (UINT64_C(1) << 52))
        return (ADLN_EINVAL);

    /* pci_boot.c adds three VGA hard decodes after the normal BARs.
     * Their BDFR keys coincide. Pair all five cells exactly, once each.
     * These aliases are never returned as mappable BARs. */
    for (i = 0; i < 3; ++i) {
        const uint32_t *r = in->reg + 5 * (i + 1);
        if (memcmp(in->reg + 5 * vga[i], fixed[i], sizeof (fixed[i])) != 0 ||
            r[1] != 0 || r[2] != 0)
            return (ADLN_EINVAL);
        for (j = 0; j < 3 && r[0] != bars[j]; ++j)
            ;
        if (j == 3 || (reg_seen & (1U << j)))
            return (ADLN_EINVAL);
        reg_seen |= 1U << j;
    }
    for (i = 0; i < in->assigned_cells; i += 5) {
        const uint32_t *a = in->assigned + i;
        if ((a[0] & ADLN_PCI_ALIAS_MASK) != 0) {
            for (j = 0; j < 3 && memcmp(a, fixed[j], sizeof (fixed[j])) != 0; ++j)
                ;
            if (j == 3 || (fixed_seen & (1U << j)))
                return (ADLN_EINVAL);
            fixed_seen |= 1U << j;
            continue;
        }
        for (j = 0; j < 3 && a[0] != (bars[j] | ADLN_PCI_RELOC_MASK); ++j)
            ;
        if (j == 3 || (assigned_seen & (1U << j)))
            return (ADLN_EINVAL);
        assigned_seen |= 1U << j;
        (void)memcpy(normal + 5 * j, a, 5 * sizeof (*a));
        if (j == 2) {
            io = cells_u64(a[1], a[2]);
            io_len = cells_u64(a[3], a[4]);
        }
    }
    if (fixed_seen != 7 || assigned_seen != 7 || reg_seen != 7)
        return (ADLN_ENOTCONTAINED);
    err = oi_npe_windows(in->ranges, in->ranges_cells, in->limit,
        windows, &nw, io, io_len);
    if (err != ADLN_OK)
        return (err);
    if ((io < 0x3bc && io + io_len > 0x3b0) ||
        (io < 0x3e0 && io + io_len > 0x3c0))
        return (ADLN_EOVERLAP);
    err = adln_pci_resources_parse_internal(in->reg, in->reg_cells,
        normal, 15, in->vendor, in->device, &in->bdf, 0x05, 0x10,
        0, 0, vga, 3, windows, nw, in->limit, 1, out);
    if (err == ADLN_OK) {
        const struct adln_pci_resource_record *bar0 =
            &out->records[out->memory_rnumber[0]];
        const struct adln_pci_resource_record *bar2 =
            &out->records[out->memory_rnumber[2]];
        if (bar0->cpu_start < ADLN_ADDR32_LIMIT ||
            bar2->cpu_start < ADLN_ADDR32_LIMIT)
            err = ADLN_ERANGE;
        for (i = 0; i < nw; ++i) {
            if (windows[i].prefetchable &&
                bar0->cpu_start < windows[i].cpu_start + windows[i].size &&
                windows[i].cpu_start < bar0->cpu_end_exclusive)
                err = ADLN_EOVERLAP;
        }
    }
    if (err != ADLN_OK)
        (void)memset(out, 0, sizeof (*out));
    return (err);
}
