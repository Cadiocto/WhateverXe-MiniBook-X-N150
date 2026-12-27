"""Supply RAM for the private kernel path, retaining the actual Gate code."""
import sys
from pathlib import Path
src, output = map(Path, sys.argv[1:])
v = Path(__file__).parent
d = (src/'immu_dvma.i').read_text()
lib = (src/'iommulib.i').read_text()
npe = (src/'npe.i').read_text()
ram = (src/'ram.c').read_text().split('extern const void *host_setup(')[0]

def edit(old, new):
    global ram
    if ram.count(old) != 1:
        raise ValueError(old)
    ram = ram.replace(old, new)

def fn(text, name):
    key = '\n'+name+'('
    pos = text.index(key)
    start = text.rindex('\n', 0, pos) + 1
    return text[start:text.index('\n}', pos)+2]+'\n'

edit('static int refs, depth, rw, tree_busy;',
     '''static int refs, depth, rw, tree_busy;
static domain_t *listed, *hashed;
static kmutex_t immu_domain_lock;
static list_t immu_xlate_domain_list;''')
edit('if(l==&unit.immu_domain_list) return &dom;',
     'if(l==&unit.immu_domain_list) return listed;')
edit('CHECK(p==&id);return &dom;', 'CHECK(p==&id);return hashed;')
pos = ram.index('void immu_regs_put64(immu_t *u,')
ram = ram[:pos]+ram[ram.index('\n}', pos)+2:]
ram += lib[lib.index('typedef struct iommulib_unit {'):lib.index('} iommulib_unit_t;')+len('} iommulib_unit_t;')]+'\n'
ram += '''static kmutex_t iommulib_lock;
static iommulib_unit_t *iommulib_list;
static void bdf_domain_insert(immu_devi_t *, domain_t *);
#define npe_ops po
struct dev_ops *ddi_get_driver(dev_info_t *d){return ((struct dev_info*)d)->devi_ops;}
'''
for key in ['iommulib_npe_pin','iommulib_npe_unpin']:
    ram += fn(lib, key)
for key in ['pgtable_alloc','pgtable_zero','pgtable_free','PTE_set_one','PDE_set_one',
            'dvma_alloc','dvma_free','immu_payload_destroy','immu_payload_data',
            'immu_payload_release','immu_payload_exchange','i_ddi_npe_buffer_v1',
            'i_ddi_npe_data_v1','i_ddi_npe_view_v1']:
    ram += fn(d, key)
a = d.index('static boolean_t\nimmu_cold_endpoint(')
b = d.index('\n}', d.index('\ni_ddi_npe_isolate_v1(', a))+2
ram += d[a:b]+'\n'+fn(npe,'npe_display_isolate')
ram += (v/'ddi.c').read_text() + (v/'exercise.c').read_text()
output.write_text(ram)

# Compile c893's PCI history and command decision in a separate translation
# unit so its actual PCIe bus types do not collide with IMMU internals.
pci = (src/'pci_boot.i').read_text()
pcie = (src/'pcie.i').read_text()
for tag, files in [('struct dev_info {', (pci,pcie,d)),
                   ('typedef struct pcie_bus {',(pci,pcie)),
                   ('typedef struct npe_audit {',(pci,pcie,d))]:
    assert len({z[z.index(tag):z.index('\n}',z.index(tag))+2] for z in files}) == 1, tag
assert 'pcie_npe_command(cdip, bus_p, reg16, tmp16);' in fn(pcie, 'pcie_initchild')
assert 'pci_npe_sample(dip,' in fn(pci, 'add_bar_reg_props')
probe = pcie[:pcie.index('} pcie_bus_t;')+len('} pcie_bus_t;')] + '\n'
probe += pcie[pcie.index('ushort_t pcie_command_default ='):pcie.index('ushort_t pcie_bdg_command_default_fw =')]
probe += fn(pci, 'pci_npe_sample') + fn(pcie, 'pcie_npe_observe') + fn(pcie, 'pcie_npe_command')
probe += (v/'pcie.c').read_text()
output.with_name('pcie.c').write_text(probe)
