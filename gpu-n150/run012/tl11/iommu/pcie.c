/*
 * RAM-only transport for pci_boot.c and pcie.c. A RAM register spy checks
 * the number, width, offset and full value of any PCI command writes.
 */
extern void abort(void);
#define ASSERT_RAM(x) do { if (!(x)) abort(); } while (0)
static pcie_bus_t bus;
static int scenario, writes;
static uint16_t command;
boolean_t ndi_port_type(dev_info_t *d, boolean_t up, uint32_t type)
{
    return d == bus.bus_dip && up;
}
void *ndi_get_bus_private(dev_info_t *d, boolean_t up) { return &bus; }
const char *ddi_driver_name(dev_info_t *d)
{
    return scenario == 72 ? "unrelated" : "vgatext";
}
major_t ddi_driver_major(dev_info_t *d) { return scenario == 73 ? (major_t)-1 : 2; }
int ddi_prop_get_int(dev_t match, dev_info_t *d, uint_t flags,
    char *name, int defvalue)
{
    ASSERT_RAM(match == (dev_t)-2 && flags == 1 && d == bus.bus_dip && defvalue == -1);
    if (!strcmp(name, "subsystem-id")) return scenario == 74 ? -1 : 0x8039;
    ASSERT_RAM(!strcmp(name, "subsystem-vendor-id"));
    return scenario == 75 ? 0x8086 : 0x1e50;
}
void pci_config_put16(ddi_acc_handle_t h, off_t off, uint16_t value)
{
    ASSERT_RAM(h == bus.bus_cfg_hdl && off == 4 && ++writes == 1);
    command = value;
}

void history(dev_info_t *dip, int test)
{
    npe_audit_t *a = &((struct dev_info *)dip)->devi_npe_audit;
    uint16_t before = test == 70 ? 6 : test == 71 ? 3 : 2;
    uint16_t intended = (before & pcie_command_default_fw) | pcie_command_default;
    ASSERT_RAM((intended & 7) == 7);
    *a = (npe_audit_t){ .na_parent = ddi_get_parent(dip) };
    scenario = test;
    writes = 0;
    command = before;
    bus = (pcie_bus_t){ .bus_dip = dip, .bus_cfg_hdl = (void *)&bus,
        .bus_bdf = test == 79 ? 0x11 : 0x10,
        .bus_dev_ven_id = test == 80 ? 0x46d58086 : 0x46d48086,
        .bus_rev_id = test == 81, .bus_hdr_type = test == 82 };
    pci_npe_sample(dip, bus.bus_bdf, test == 69 ? 6 : before);
    if (test == 76) a->na_parent = 0;
    if (test == 77) a->na_dma_blocked = 0;
    if (test == 78) pci_npe_sample(dip, bus.bus_bdf, before);
    pcie_npe_command(dip, &bus, before, intended);
    if (test < 70 || test == 78) {
        ASSERT_RAM(!writes && command == 2);
    } else {
        ASSERT_RAM(writes == 1 && command == intended);
    }
    if (test < 69)
        ASSERT_RAM(a->na_history.nch_boot == 2 && a->na_history.nch_before == 2 &&
            a->na_history.nch_intended == 2 && a->na_observed && a->na_sampled);
}
