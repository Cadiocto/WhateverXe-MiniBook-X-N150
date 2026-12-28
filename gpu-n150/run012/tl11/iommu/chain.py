"""Combine the two actual Gate paths without defining a mock NPE recipient."""
from pathlib import Path
import sys

gate, console, out = map(Path, sys.argv[1:])
g = (gate / 'test.c').read_text()
c = (console / 'test.c').read_text()
for tag in ['struct dev_info {', 'struct dev_ops {', 'typedef struct npe_panel {',
            'typedef struct npe_display {', 'typedef struct npe_audit {']:
    a,b = [z[z.index(tag):z.index('\n}', z.index(tag))+2] for z in (c,g)]
    assert a == b, tag

def replace(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)

# Retain the compiler output of vgt_enter through vgatext_npe_transfer.
# Use the common c893 dev_info and the Gate fixture for all tree operations.
c, f = c.split('/*\n * RAM-only DDI fixture', 1)
c = replace(c, 'static struct dev_ops vgatext_ops;', 'extern struct dev_ops vgatext_ops;')
f = f[f.index('extern int puts('):]
f = replace(f, 'static struct dev_info dev, parent, root;', 'extern struct dev_info dev;')
f = replace(f, 'static npe_panel_t panel;', '')
f = f[:f.index('int servicing_interrupt(')] + 'void membar_exit(void) { }\n' + f[f.index('int ddi_get_instance('):]
f = f[:f.index('struct dev_ops *ddi_get_driver(')] + f[f.index('void *ddi_get_driver_private('):]
f = f[:f.index('int ddi_prop_lookup_int_array(')] + f[f.index('int ddi_dev_regsize('):]
f = f[:f.index('hrtime_t gethrtime(')] + f[f.index('clock_t drv_usectohz('):]
f = f[:f.index('int lkpi_npe_accept(')]
# Preserve this joined fixture's translated memory ranges. BAR4 and VGA
# properties match the saved profile, unlike the old two-resource image.
f = replace(f, '0x04U ^ (fault == BAD_BAR0)', '0x10000004U ^ (fault == BAD_BAR0)')
f = replace(f, '0x0cU ^ (fault == BAD_BAR2)', '0x2000000cU ^ (fault == BAD_BAR2)')
f = replace(f, '0x60U ^ (fault == BAD_MEM_HI)', '0')
f = replace(f, 'case 0x1c: return (0x40U);', 'case 0x1c: return (0);')
c += f + '''
int video(npe_panel_t *p, struct lkpi_npe_stage *stage, struct lkpi_npe_stage **result)
{
    fault = now = lock = maps = cfg = 0;
    sc = (struct vgatext_softc){ .devi = DIP, .gfxp_state = (void *)&gfx,
        .npe_stage = stage };
    gfx = (struct gfxp_fb_softc){ .devi = DIP, .flags = 1,
        .fb_type = GFXP_BITMAP, .console = (union gfx_console *)&fb_info };
    fb_info = (fb_info_t){ .pitch = 4800, .depth = 32, .bpp = 4,
        .screen = { .x = 1200, .y = 1920 }, .fb_type = FB_TYPE_RGB,
        .fb_size = 2250 * 4096, .fb = buffers, .shadow_fb = buffers + 1,
        .rgb = { .red = { 16, 8 }, .green = { 8, 8 }, .blue = { 0, 8 } },
        .paddr = p->display.cpu[1] + p->display.aperture_offset };
    mmio[0x180/4] = 0x84000000U;
    mmio[0x188/4] = 75;
    mmio[0x190/4] = (1919U << 16) | 1199U;
    mmio[0x19c/4] = p->display.aperture_offset;
    mmio[0x1ac/4] = p->display.aperture_offset;
    mmio[0x40/4] = 1;
    for (unsigned i = 0; i < p->display.pages; i++)
        ggtt[p->display.aperture_offset/4096 + i] = p->display.ggtt[i];
    for (unsigned i = 0; i < p->aux[0].pages; i++)
        ggtt[p->aux[0].offset/4096 + i] = p->aux[0].ggtt[i];
    int e = vgatext_npe_transfer(DIP, p, 3, result);
    if (dev.devi_npe_audit.na_isolation) {
        CHECK(!vgt_enter(&sc) && cfg == 1 && maps == 2);
    } else {
        CHECK(!cfg && !maps && !sc.npe_busy);
    }
    return e;
}
'''
c = replace(c, '    fault = now = lock = maps = cfg = 0;', '    command=2; fault = now = lock = maps = cfg = 0;')
c = replace(c, 'uint16_t pci_config_get16(ddi_acc_handle_t h, off_t off)', 'int command;\nddi_acc_handle_t config(void) { return CFG; }\nuint16_t pci_config_get16(ddi_acc_handle_t h, off_t off)')
c = replace(c, 'fault == BAD_COMMAND ? 6 : 2', 'fault == BAD_COMMAND ? 6 : command')
(out/'video.c').write_text(c)

# Only the pre-existing RAM fixtures below this point are changed.
g = replace(g, 'static struct dev_ops po, co;', '''static struct dev_ops po;
struct dev_ops vgatext_ops;
#define co vgatext_ops''')
g = replace(g, 'static struct dev_info dev, parent;', 'struct dev_info dev, parent;')
g = replace(g, 'static int refs, depth, rw, tree_busy;', 'static int refs, depth, rw, tree_busy, display_ref;')
g = replace(g, 'void ndi_hold_devi(dev_info_t *d){CHECK(depth==2);refs++;}',
    '''void ndi_hold_devi(dev_info_t *d) {
    CHECK(depth == 2);
    if (d == (void *)&dev && !display_ref) display_ref++;
    else refs++;
}''')
g = replace(g, 'void ndi_rele_devi(dev_info_t *d){CHECK(depth==2&&refs);refs--;}',
    '''void ndi_rele_devi(dev_info_t *d) {
    if (!depth) CHECK(d == (void *)&dev && --display_ref == 0);
    else CHECK(depth == 2 && refs-- > 0);
}''')
g = g[:g.index('static int consume(dev_info_t *d, void *arg)')] + '''
struct lkpi_npe_stage;
static struct lkpi_npe_stage *retained;
extern int video(npe_panel_t *,struct lkpi_npe_stage *,struct lkpi_npe_stage **);
extern int lkpi_npe_data_alloc(struct lkpi_npe_stage *,uint32_t *,size_t);
extern int lkpi_npe_data_discard(struct lkpi_npe_stage *,uint32_t *,size_t);
extern int lkpi_npe_dormant(struct lkpi_npe_stage *,uint32_t *,size_t);
''' + g[g.index('static int start(int test)'):]
g = g[:g.index('    switch(test) {')] + '''
    display_ref = 0;
    retained = 0;
    panel.driver = 0;
    panel.display.aperture_offset = 4096;
    panel.display.io_base = 0x3000;
    for (int i=0;i<2;i++) panel.display.cpu[i] = panel.display.bus[i];
    return video(&panel, fixture((void*)&dev,0), &retained);
}
#include "end-remove.h"
int main(void)
{
    const int tests[] = {5, 14, 41, 42, 43, 44, 48, 52, 68, 83, 0};
    for (unsigned n=0;n<sizeof tests/sizeof *tests;n++) {
        int i = tests[n];
        int e = start(i);
        int three = i == 83;
        if (i==5 || i==14) {
            CHECK(e && !retained && !display_ref && !audit->na_isolation && !posts);
        } else if (i==41 || i==42 || i==48 || i==52) {
            CHECK(e && !retained && display_ref && audit->na_quarantine && !disposals);
        } else {
            CHECK(!e && retained && display_ref && cold.activated && posts==2);
            for (int k=0;k<3072;k++) words[k] = (k+1)*131U ^ (n+1)*127U;
            CHECK(lkpi_npe_dormant(retained,words,3071));
            CHECK((!lkpi_npe_dormant(retained,words,3072)) == (!i || three));
            CHECK(lkpi_npe_dormant(retained,words,3072));
            if (i && !three) CHECK(audit->na_quarantine && !disposals && !returned);
            else CHECK(disposals==(three ? 31 : 63) && returned==1 && frames==5 && posts==5 &&
                retired==4 && !maps && !(ce.lo & 1));
            for (int k=0;k<3072;k++) CHECK(words[k] == ((k+1)*131U ^ (n+1)*127U));
        }
        CHECK(!depth && !refs && !rw && !locks);
    }
    outprint("PASS RAM vgatext -> NPE -> VT-d 39/48-bit -> LKPI accept + dormant -> STOP -> 3072 unchanged words and 9 negative routes\\n");
    for (int i=0;i<21;i++) {
        alloc_fault=i;
        handles=frees=memory=0;
        int three=i==12;
        int route=three ? 83 : i==13 ? 43 : i==14 ? 44 : i==15 ? 68 : 0;
        CHECK(!start(route) && retained && display_ref && posts==2);
        for (int k=0;k<3072;k++) words[k] = (k+17)*131U ^ (i+3)*127U;
        CHECK(lkpi_npe_data_alloc(retained,words,3071));
        int error=lkpi_npe_data_alloc(retained,words,3072);
        CHECK(!handles && !depth && !refs && !rw && !locks);
        CHECK(lkpi_npe_data_alloc(retained,words,3072));
        CHECK(lkpi_npe_dormant(retained,words,3072));
        if (error) {
            if (i==4) {
                CHECK(cold.stranded && audit->na_quarantine && memory && !frees &&
                    !returned && maps && posts==2);
            } else if (i==13) {
                CHECK(!cold.stranded && audit->na_quarantine && memory && !frees &&
                    !returned && maps && posts==3);
            } else {
                CHECK(i>=1 && i<=11 && i!=5 && !memory && !maps && returned &&
                    frees==(i>2) && posts==2 && !rec->nr_buffer);
            }
            continue;
        }
        CHECK(posts==3 && memory==1 && !frees && !disposals && !returned &&
            rec->nr_buffer==&payload && payload.lease==retained && payload.mem &&
            payload.storage==(void*)backing && !payload.dma && !payload.uncertain);
        for(int k=0;k<3;k++) {
            CHECK(!payload.page[k+3] && !payload.link[k+3]);
            CHECK(payload.pa[k+3]==(0x600 + (k*0x311))*4096);
            CHECK(((uint64_t*)payload.va[2])[k]==(payload.pa[k+3]|3));
        }
        for (int k=0;k<3072;k++) CHECK(backing[k]==words[k]);
        __builtin_memset(words,0,sizeof words);
        /* Only the mapping changes, after initialization. */
        if(i>=18) alloc_fault=100+i-18;
        if(i==16) payload.va[5]=payload.va[4];
        if(i==17) ((uint64_t*)payload.va[2])[3]=payload.edge[5];
        CHECK(lkpi_npe_data_discard(retained,words,3073));
        error=lkpi_npe_data_discard(retained,words,3072);
        CHECK(!depth && !refs && !rw && !locks);
        CHECK(lkpi_npe_data_discard(retained,words,3072));
        if(i==5 || i>=14) {
            CHECK(error && !frees && !returned && memory && maps && !disposals);
            if(i==5 || i>=18) CHECK(cold.stranded && audit->na_quarantine);
            if(i>=18) {
                CHECK(payload.uncertain);
                for (int k=0;k<3072;k++)
                    CHECK(!words[k] && backing[k]==((k+17)*131U ^ (i+3)*127U));
            }
        } else {
            CHECK((!i || three) && !error && !maps && !memory && posts==5 &&
                retired==4 && returned==1 && frees==1 && disposals==(three ? 3 : 7));
            for (int k=0;k<3072;k++) CHECK(words[k]==((k+17)*131U ^ (i+3)*127U));
        }
    }
    outprint("PASS RAM DDI wired pages: 39/48-bit, 19 failures including three changed translations, one terminal release on success\\n");
    for (int i=0;i<11;i++) {
        extern int run_active(uint32_t *, int);
        alloc_fault=handles=frees=memory=0;
        CHECK(!start(i==10 ? 68 : (i&1 ? 83 : 0)));
        for(int k=0;k<3072;k++) words[k]=(i+23)*987U^k*17U;
        int e=run_active(words,i);
        CHECK(!depth && !locks && !refs && !rw);
        if ((i>=4 && i<=6) || i>=8)
            CHECK(e && !returned && !disposals && memory && !frees);
        else
            CHECK(!e && returned==1 && posts==5 && !memory && frees==1);
        for(int k=0;k<3072;k++) CHECK(words[k]==((i+23)*987U^k*17U));
    }
    outprint("PASS RAM LKPI CLAIM, private GEM visit, STOP and release: 11 cases with mock DRM and PCI\\n");
    for (int i=0;i<END_CASES;i++) {
        extern int run_probe(uint32_t *, int);
        alloc_fault=handles=frees=memory=0;
        CHECK(!start(i==11 || i==20 ? 68 : (i&1 ? 83 : 0)));
        if (i>=END_REMOVE)
            for (int k=0;k<3072;k++) words[k]=(i+23)*987U^k*17U;
        int e=run_probe(words,i);
        CHECK(!depth && !locks && !refs && !rw);
        if (i>=END_REMOVE)
            for (int k=0;k<3072;k++) CHECK(words[k]==((i+23)*987U^k*17U));
        if (i==79 || i==80 || i>END_REMOVE) {
            /* Loss of the final TLB check follows a consumed revoke. */
            CHECK(display_ref && maps && posts==(i==END_TLB_LOST ? 5 : 3) &&
                rec->nr_buffer==&payload &&
                payload.lease==retained && payload.storage==(void*)backing);
            for (int k=0;k<3072;k++) CHECK(backing[k]==words[k]);
        }
        if ((i>=8 && i<12) || (i>=19 && i!=40 && i<=45) || i==48 || (i>=50 && i!=53 && i!=END_REMOVE)) CHECK(e && !returned && !disposals && memory && !frees);
        else CHECK(!e && returned==1 && posts==5 && !memory && frees==1);
    }
    outprint("PASS RAM held driver probe: 12 probe and 69 lifecycle cases including 2 real cancellations before BEGIN with mock driver and DRM\\n");
    outprint("PASS RAM CHECK-3 END busy before remove, reserved cancel retry and 3 retained failures. One client cancellation receipt, failures retained, simulated GT, no GPU execution.\\n");
    return 0;
}
'''
(out/'test.c').write_text(g+'\nuintptr_t test_backing(void) { return (uintptr_t)backing; }\n')
