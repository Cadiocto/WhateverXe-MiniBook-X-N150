#include "adln_pci_ranges.h"
#if defined(_KERNEL) && defined(__illumos__)
#include <sys/systm.h>
#else
#include <string.h>
#endif

static uint64_t
cells_to_u64(uint32_t high, uint32_t low)
{
    return (((uint64_t)high) << 32) | (uint64_t)low;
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
range_space_valid(uint32_t space)
{
    return (space == ADLN_PCI_IO_ADDR ||
        space == ADLN_PCI_MEM32_ADDR || space == ADLN_PCI_MEM64_ADDR);
}

static int
range_tuple_valid(const struct adln_pci_nexus_range *r, uint64_t pa_limit)
{
    uint64_t child_end, parent_end;

    if (r == NULL || !range_space_valid(r->child_space) ||
        (r->prefetchable != -1 && r->prefetchable != 0 &&
        r->prefetchable != 1))
        return (ADLN_EINVAL);
    if ((r->parent_is_cpu != 0 && r->parent_is_cpu != 1) ||
        (r->prefetchable == -1 &&
        r->provenance != ADLN_TRANSLATION_NATIVE_X86_ROOTNEX) ||
        (r->provenance == ADLN_TRANSLATION_NATIVE_X86_ROOTNEX &&
        (r->parent_address != r->child_bus_start || r->prefetchable != -1)))
        return (ADLN_EINVAL);
    if (r->size == 0)
        return (ADLN_EEMPTY);
    if (add_u64(r->child_bus_start, r->size, &child_end) != ADLN_OK ||
        add_u64(r->parent_address, r->size, &parent_end) != ADLN_OK)
        return (ADLN_EOVERFLOW);
    if (r->child_space == ADLN_PCI_MEM32_ADDR &&
        child_end > (UINT64_C(1) << 32))
        return (ADLN_ERANGE);
    if (r->parent_is_cpu) {
        if (r->parent_space != ADLN_NEXUS_PARENT_CPU ||
            (r->provenance != ADLN_TRANSLATION_RANGES &&
            r->provenance != ADLN_TRANSLATION_NATIVE_X86_ROOTNEX))
            return (ADLN_EINVAL);
        if (parent_end > pa_limit)
            return (ADLN_ERANGE);
        if (r->child_space != ADLN_PCI_IO_ADDR &&
            (((r->child_bus_start | r->parent_address | r->size) &
            (ADLN_PAGE_SIZE - 1)) != 0))
            return (ADLN_EALIGN);
        if (r->child_space == ADLN_PCI_IO_ADDR &&
            r->provenance == ADLN_TRANSLATION_NATIVE_X86_ROOTNEX)
            return (ADLN_EINVAL);
    } else if (r->parent_space == ADLN_NEXUS_PARENT_IOPORT) {
        if (r->child_space != ADLN_PCI_IO_ADDR || r->provenance != 0 ||
            parent_end > (UINT64_C(1) << 32))
            return (ADLN_EINVAL);
    } else {
        if (!range_space_valid(r->parent_space) ||
            r->parent_space != r->child_space || r->provenance != 0)
            return (ADLN_EINVAL);
        if (r->parent_space == ADLN_PCI_MEM32_ADDR &&
            parent_end > (UINT64_C(1) << 32))
            return (ADLN_ERANGE);
        if (r->child_space != ADLN_PCI_IO_ADDR &&
            (((r->child_bus_start | r->parent_address | r->size) &
            (ADLN_PAGE_SIZE - 1)) != 0))
            return (ADLN_EALIGN);
    }
    return (ADLN_OK);
}

int
adln_pci_ranges_parse(const uint32_t *cells, size_t cell_count,
    enum adln_pci_ranges_parent_kind parent_kind,
    unsigned int parent_address_cells, uint64_t pa_limit,
    struct adln_pci_nexus_range *out, size_t capacity, size_t *out_count)
{
    struct adln_pci_nexus_range value[ADLN_PCI_MAX_RANGE_TUPLES];
    size_t tuple_cells, count, i, j;

    if (out_count == NULL)
        return (ADLN_EINVAL);
    *out_count = 0;
    if (capacity > 0 && capacity <= ADLN_PCI_MAX_RANGE_TUPLES && out != NULL)
        (void)memset(out, 0, capacity * sizeof (*out));
    (void)memset(value, 0, sizeof (value));

    if (cells == NULL || out == NULL || cell_count == 0 ||
        capacity == 0 || capacity > ADLN_PCI_MAX_RANGE_TUPLES ||
        pa_limit < (UINT64_C(1) << 32) || pa_limit > (UINT64_C(1) << 52) ||
        (pa_limit & (pa_limit - 1)) != 0)
        return (ADLN_EINVAL);
    if ((parent_kind == ADLN_PCI_RANGES_PARENT_CPU && parent_address_cells != 2) ||
        (parent_kind == ADLN_PCI_RANGES_PARENT_PCI && parent_address_cells != 3) ||
        (parent_kind != ADLN_PCI_RANGES_PARENT_CPU &&
        parent_kind != ADLN_PCI_RANGES_PARENT_PCI))
        return (ADLN_EINVAL);

    tuple_cells = 3U + parent_address_cells + 2U;
    if (cell_count % tuple_cells != 0)
        return (ADLN_EINVAL);
    count = cell_count / tuple_cells;
    if (count == 0 || count > capacity || count > ADLN_PCI_MAX_RANGE_TUPLES)
        return (ADLN_ERANGE);

    for (i = 0; i < count; ++i) {
        const uint32_t *p = cells + i * tuple_cells;
        struct adln_pci_nexus_range *r = &value[i];
        uint32_t child_hi = p[0];
        uint64_t child_end, parent_end;
        int error;

        r->child_space = child_hi & ADLN_PCI_ADDR_MASK;
        if (!range_space_valid(r->child_space) ||
            (child_hi & (ADLN_PCI_BDFR_MASK | ADLN_PCI_ALIAS_MASK |
            ADLN_PCI_RESERVED_MASK)) != 0 ||
            (r->child_space == ADLN_PCI_IO_ADDR &&
            (child_hi & ADLN_PCI_PREFETCH_MASK) != 0))
            return (ADLN_EINVAL);
        r->child_bus_start = cells_to_u64(p[1], p[2]);
        r->prefetchable = (child_hi & ADLN_PCI_PREFETCH_MASK) != 0;
        if (parent_kind == ADLN_PCI_RANGES_PARENT_CPU) {
            r->parent_is_cpu = (r->child_space != ADLN_PCI_IO_ADDR);
            r->parent_space = r->parent_is_cpu ?
                ADLN_NEXUS_PARENT_CPU : ADLN_NEXUS_PARENT_IOPORT;
            r->parent_address = cells_to_u64(p[3], p[4]);
            r->provenance = r->parent_is_cpu ? ADLN_TRANSLATION_RANGES : 0;
        } else {
            uint32_t parent_hi = p[3];
            r->parent_space = parent_hi & ADLN_PCI_ADDR_MASK;
            if ((parent_hi & (ADLN_PCI_BDFR_MASK | ADLN_PCI_ALIAS_MASK |
                ADLN_PCI_RESERVED_MASK)) != 0 ||
                !range_space_valid(r->parent_space) ||
                r->parent_space != r->child_space ||
                ((parent_hi & ADLN_PCI_PREFETCH_MASK) != 0) !=
                (r->prefetchable != 0) ||
                ((parent_hi & ADLN_PCI_RELOC_MASK) != 0) !=
                ((child_hi & ADLN_PCI_RELOC_MASK) != 0))
                return (ADLN_EINVAL);
            r->parent_address = cells_to_u64(p[4], p[5]);
            r->parent_is_cpu = 0;
            r->provenance = 0;
        }
        r->size = cells_to_u64(p[3 + parent_address_cells],
            p[4 + parent_address_cells]);
        error = range_tuple_valid(r, pa_limit);
        if (error != ADLN_OK)
            return (error);
        error = add_u64(r->child_bus_start, r->size, &child_end);
        if (error != ADLN_OK)
            return (error);
        error = add_u64(r->parent_address, r->size, &parent_end);
        if (error != ADLN_OK)
            return (error);
        (void)child_end;
        (void)parent_end;

        for (j = 0; j < i; ++j) {
            uint64_t prev_end;
            if (value[j].child_space != r->child_space)
                continue;
            if (add_u64(value[j].child_bus_start, value[j].size,
                &prev_end) != ADLN_OK)
                return (ADLN_EOVERFLOW);
            if (r->child_bus_start < prev_end &&
                value[j].child_bus_start < child_end)
                return (ADLN_EOVERLAP);
        }
    }
    (void)memcpy(out, value, count * sizeof (*out));
    *out_count = count;
    return (ADLN_OK);
}

int
adln_pci_native_x86_rootnex_identity(uint32_t space, uint64_t bus_start,
    uint64_t size, uint64_t pa_limit, int source_path_proven,
    struct adln_pci_nexus_range *out)
{
    struct adln_pci_nexus_range value;
    int error;

    if (out == NULL)
        return (ADLN_EINVAL);
    (void)memset(out, 0, sizeof (*out));
    if (source_path_proven != 1 ||
        pa_limit < (UINT64_C(1) << 32) || pa_limit > (UINT64_C(1) << 52) ||
        (pa_limit & (pa_limit - 1)) != 0 ||
        (space != ADLN_PCI_MEM32_ADDR && space != ADLN_PCI_MEM64_ADDR))
        return (ADLN_EINVAL);
    (void)memset(&value, 0, sizeof (value));
    value.child_space = space;
    value.parent_space = ADLN_NEXUS_PARENT_CPU;
    value.child_bus_start = bus_start;
    value.parent_address = bus_start;
    value.size = size;
    value.prefetchable = -1; /* rootnex preserves the address, not PCI prefetch */
    value.parent_is_cpu = 1;
    value.provenance = ADLN_TRANSLATION_NATIVE_X86_ROOTNEX;
    error = range_tuple_valid(&value, pa_limit);
    if (error != ADLN_OK)
        return (error);
    *out = value;
    return (ADLN_OK);
}

int
adln_pci_nexus_compose(const struct adln_pci_nexus_layer *layers,
    size_t layer_count, uint64_t pa_limit, struct adln_nexus_window *out,
    size_t out_capacity, size_t *out_count)
{
    struct adln_nexus_window value[ADLN_PCI_MAX_RANGE_TUPLES];
    size_t first_count, i, layer_index, made = 0;

    if (out_count == NULL)
        return (ADLN_EINVAL);
    *out_count = 0;
    if (out != NULL && out_capacity > 0 &&
        out_capacity <= ADLN_PCI_MAX_RANGE_TUPLES)
        (void)memset(out, 0, out_capacity * sizeof (*out));
    (void)memset(value, 0, sizeof (value));
    if (layers == NULL || out == NULL || layer_count == 0 ||
        layer_count > ADLN_PCI_MAX_NEXUS_LAYERS ||
        out_capacity == 0 || out_capacity > ADLN_PCI_MAX_RANGE_TUPLES ||
        pa_limit < (UINT64_C(1) << 32) || pa_limit > (UINT64_C(1) << 52) ||
        (pa_limit & (pa_limit - 1)) != 0)
        return (ADLN_EINVAL);
    for (layer_index = 0; layer_index < layer_count; ++layer_index) {
        if (layers[layer_index].ranges == NULL || layers[layer_index].count == 0 ||
            layers[layer_index].count > ADLN_PCI_MAX_RANGE_TUPLES)
            return (ADLN_EINVAL);
    }
    first_count = layers[0].count;
    if (first_count > out_capacity)
        return (ADLN_ERANGE);

    for (i = 0; i < first_count; ++i) {
        struct adln_pci_nexus_range span = layers[0].ranges[i];
        size_t k;
        int error = range_tuple_valid(&span, pa_limit);
        if (error != ADLN_OK)
            return (error);
        if (span.child_space == ADLN_PCI_IO_ADDR)
            continue; /* I/O-port ranges are inventoried separately, not MMIO windows. */

        for (k = 1; k < layer_count; ++k) {
            const struct adln_pci_nexus_range *next = layers[k].ranges;
            size_t n, matches = 0, chosen = 0;
            uint64_t current_end;

            if (span.parent_is_cpu)
                return (ADLN_EINVAL); /* a parent CPU mapping must be the final layer */
            if (add_u64(span.parent_address, span.size,
                &current_end) != ADLN_OK)
                return (ADLN_EOVERFLOW);
            for (n = 0; n < layers[k].count; ++n) {
                uint64_t next_end;
                if (next[n].child_space != span.parent_space ||
                    (span.prefetchable != -1 && next[n].prefetchable != -1 &&
                    next[n].prefetchable != span.prefetchable))
                    continue;
                error = range_tuple_valid(&next[n], pa_limit);
                if (error != ADLN_OK)
                    return (error);
                if (add_u64(next[n].child_bus_start, next[n].size,
                    &next_end) != ADLN_OK)
                    return (ADLN_EOVERFLOW);
                if (span.parent_address >= next_end ||
                    current_end <= next[n].child_bus_start)
                    continue;
                /* Even a second *partial* hit invalidates this translation. */
                if (span.parent_address < next[n].child_bus_start ||
                    current_end > next_end)
                    return (ADLN_EOVERLAP);
                chosen = n;
                ++matches;
            }
            if (matches == 0)
                return (ADLN_ENOTCONTAINED);
            if (matches != 1)
                return (ADLN_EOVERLAP);
            {
                const struct adln_pci_nexus_range *edge = &next[chosen];
                uint64_t offset = span.parent_address - edge->child_bus_start;
                uint64_t translated;
                error = add_u64(edge->parent_address, offset, &translated);
                if (error != ADLN_OK)
                    return (error);
                span.parent_space = edge->parent_space;
                span.parent_address = translated;
                if (edge->prefetchable != -1)
                    span.prefetchable = edge->prefetchable;
                span.parent_is_cpu = edge->parent_is_cpu;
                span.provenance = edge->provenance;
            }
        }
        if (!span.parent_is_cpu ||
            (span.provenance != ADLN_TRANSLATION_RANGES &&
            span.provenance != ADLN_TRANSLATION_NATIVE_X86_ROOTNEX))
            return (ADLN_ENOTCONTAINED);
        if (span.parent_address > pa_limit ||
            span.size > pa_limit - span.parent_address)
            return (ADLN_ERANGE);
        value[made].address_space = span.child_space;
        /* A direct rootnex edge above a bridge says nothing about
         * identity at the bridge. Preserve the full path's provenance. */
        value[made].provenance = layer_count == 1 ? span.provenance :
            ADLN_TRANSLATION_RANGES;
        value[made].bus_start = layers[0].ranges[i].child_bus_start;
        value[made].cpu_start = span.parent_address;
        value[made].size = span.size;
        value[made].prefetchable = span.prefetchable;
        ++made;
    }
    if (made == 0)
        return (ADLN_ENOTCONTAINED);
    for (i = 0; i < made; ++i) {
        size_t j;
        uint64_t end_i = value[i].bus_start + value[i].size;
        for (j = 0; j < i; ++j) {
            uint64_t end_j = value[j].bus_start + value[j].size;
            if (value[i].address_space == value[j].address_space &&
                value[i].bus_start < end_j && value[j].bus_start < end_i)
                return (ADLN_EOVERLAP);
        }
    }
    (void)memcpy(out, value, made * sizeof (*out));
    *out_count = made;
    return (ADLN_OK);
}
