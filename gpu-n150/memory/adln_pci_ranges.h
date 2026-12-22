#ifndef ADLN_PCI_RANGES_H
#define ADLN_PCI_RANGES_H

#include "adln_pci_resources.h"

#define ADLN_PCI_MAX_RANGE_TUPLES 32U
#define ADLN_PCI_MAX_NEXUS_LAYERS 8U
#define ADLN_NEXUS_PARENT_CPU 0U
#define ADLN_NEXUS_PARENT_IOPORT UINT32_C(0x10000000)

enum adln_pci_ranges_parent_kind {
    ADLN_PCI_RANGES_PARENT_CPU = 1,
    ADLN_PCI_RANGES_PARENT_PCI = 2
};

/* One five/ seven/eight-cell ranges tuple, normalized without losing spaces. */
struct adln_pci_nexus_range {
    uint32_t child_space;
    uint32_t parent_space;       /* CPU sentinel or parent PCI address-space type */
    uint64_t child_bus_start;
    uint64_t parent_address;
    uint64_t size;
    int prefetchable;           /* -1 when native rootnex has no range flag */
    int parent_is_cpu;
    uint32_t provenance;         /* meaningful only for parent_is_cpu */
};

struct adln_pci_nexus_layer {
    const struct adln_pci_nexus_range *ranges;
    size_t count;
};

/*
 * Parse a PCI ranges property. child-address-cells are the PCI-mandated 3;
 * parent-address-cells are explicitly supplied from the actual parent node.
 * CPU parents use two cells; PCI parents use three. A missing/empty property
 * is not identity: callers must provide a source-proven rootnex identity edge.
 */
int adln_pci_ranges_parse(const uint32_t *cells, size_t cell_count,
    enum adln_pci_ranges_parent_kind parent_kind,
    unsigned int parent_address_cells, uint64_t cpu_pa_limit_exclusive,
    struct adln_pci_nexus_range *out, size_t out_capacity, size_t *out_count);

/*
 * Construct the one identity edge permitted by the pinned native x86 rootnex
 * source path. source_path_proven must be true only after the actual ancestry
 * has been verified; the helper does not discover or authenticate that path.
 */
int adln_pci_native_x86_rootnex_identity(uint32_t address_space,
    uint64_t bus_start, uint64_t size, uint64_t cpu_pa_limit_exclusive,
    int source_path_proven, struct adln_pci_nexus_range *out);

/* Layers are ordered from the device's PCI bus towards the CPU root. */
int adln_pci_nexus_compose(const struct adln_pci_nexus_layer *layers,
    size_t layer_count, uint64_t cpu_pa_limit_exclusive,
    struct adln_nexus_window *out, size_t out_capacity, size_t *out_count);

#endif
