#ifndef ADLN_PCI_RESOURCES_H
#define ADLN_PCI_RESOURCES_H
#include "adln_bar_inventory.h"

#define ADLN_PCI_REGSPEC_CELLS 5U
#define ADLN_PCI_MAX_REGS 32U
#define ADLN_PCI_MAX_TRANSLATIONS 16U
#define ADLN_PCI_HARDDEC_VGA 3U
#define ADLN_PCI_CONFIG_ADDR 0x00000000U
#define ADLN_PCI_IO_ADDR     0x01000000U
#define ADLN_PCI_MEM32_ADDR  0x02000000U
#define ADLN_PCI_MEM64_ADDR  0x03000000U
#define ADLN_PCI_ADDR_MASK   0x03000000U
#define ADLN_PCI_ALIAS_MASK  0x20000000U
#define ADLN_PCI_PREFETCH_MASK 0x40000000U
#define ADLN_PCI_RELOC_MASK  0x80000000U
#define ADLN_PCI_RESERVED_MASK 0x1c000000U
#define ADLN_PCI_BDFR_MASK   0x00ffffffU
#define ADLN_PCI_REG_MASK    0x000000ffU
#define ADLN_PCI_BAR0_REG    0x10U
#define ADLN_PCI_BAR5_REG    0x24U
#define ADLN_PCI_ROM_REG     0x30U

enum adln_pci_resource_kind {
    ADLN_PCI_RESOURCE_CONFIG = 0,
    ADLN_PCI_RESOURCE_MEMORY = 1,
    ADLN_PCI_RESOURCE_IO = 2,
    ADLN_PCI_RESOURCE_ROM = 3,
    ADLN_PCI_RESOURCE_ALIAS = 4,
    ADLN_PCI_RESOURCE_LEGACY_VGA = 5
};

enum adln_translation_provenance {
    ADLN_TRANSLATION_RANGES = 1,
    ADLN_TRANSLATION_NATIVE_X86_ROOTNEX = 2
};

struct adln_pci_bdf {
    uint8_t bus;
    uint8_t device;
    uint8_t function;
};

struct adln_nexus_window {
    uint32_t address_space;
    uint32_t provenance;
    uint64_t bus_start;
    uint64_t cpu_start;
    uint64_t size;
    int prefetchable; /* -1 if source has no cacheability flag */
};

struct adln_pci_resource_record {
    enum adln_pci_resource_kind kind;
    unsigned int rnumber;       /* tuple index in reg, never a BAR number */
    unsigned int bar_slot;      /* valid for MEMORY and IO */
    uint32_t pci_phys_hi;
    uint64_t bus_start;
    uint64_t size;
    uint64_t cpu_start;          /* only valid for MEMORY */
    uint64_t cpu_end_exclusive;  /* only valid for MEMORY */
    int is_64bit;
    int prefetchable;
};

struct adln_pci_resource_inventory {
    struct adln_memory_bar memory_bars[6];
    size_t memory_count;
    uint8_t memory_slot_mask;
    uint8_t io_slot_mask;
    uint8_t consumed_upper_slot_mask;
    size_t rom_count;
    size_t alias_count;
    size_t legacy_vga_count;
    unsigned int memory_rnumber[6];
    unsigned int io_rnumber[6];
    struct adln_pci_resource_record records[ADLN_PCI_MAX_REGS];
    size_t record_count;
};

/*
 * reg and assigned-addresses are arrays of 32-bit cells, five per tuple.
 * expected masks/counts must come from an independent platform manifest.
 * translation windows must already be derived from a proven nexus path:
 * either an explicit ranges property or the pinned native x86 rootnex path.
 * The parser never assumes bus-to-CPU identity mapping.
 */
int adln_pci_resources_parse(const uint32_t *reg_cells, size_t reg_cell_count,
    const uint32_t *assigned_cells, size_t assigned_cell_count,
    uint16_t vendor, uint16_t device, const struct adln_pci_bdf *bdf,
    uint8_t expected_memory_mask, uint8_t expected_io_mask,
    size_t expected_rom_count, size_t expected_alias_count,
    const unsigned int *legacy_vga_rnumbers, size_t legacy_vga_count,
    const struct adln_nexus_window *windows, size_t window_count,
    uint64_t cpu_pa_limit_exclusive, struct adln_pci_resource_inventory *out);

/* Only for the independently identified 00:02.0 ADL-N VGA profile.
 * The caller must establish native (non-XPV) npe directly below rootnex.
 * Properties are unmodified host-order uint32_t cells. limit is an external
 * exclusive CPU PA ceiling. No DMA address inference or live access here. */
struct adln_oi_npe_input {
    struct adln_pci_bdf bdf;
    uint16_t vendor, device;
    uint32_t class_code;
    int direct_native_npe;
    const uint32_t *reg, *assigned, *ranges;
    size_t reg_cells, assigned_cells, ranges_cells;
    uint64_t limit;
};

int adln_oi_npe_resources(const struct adln_oi_npe_input *,
    struct adln_pci_resource_inventory *);

#endif
