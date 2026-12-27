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
f = replace(f, '0x40000004U', '0x10000004U')
f = replace(f, '0x8000000cU', '0x2000000cU')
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
extern int lkpi_npe_dormant(struct lkpi_npe_stage *,uint32_t *,size_t);
''' + g[g.index('static int start(int test)'):]
g = g[:g.index('    switch(test) {')] + '''
    display_ref = 0;
    retained = 0;
    panel.driver = 0;
    panel.display.aperture_offset = 4096;
    for (int i=0;i<2;i++) panel.display.cpu[i] = panel.display.bus[i];
    return video(&panel, fixture((void*)&dev,0), &retained);
}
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
            else CHECK(disposals==(three ? 31 : 63) && returned==1 && frames==5 && posts==4 &&
                retired==4 && !maps && !(ce.lo & 1));
            for (int k=0;k<3072;k++) CHECK(words[k] == ((k+1)*131U ^ (n+1)*127U));
        }
        CHECK(!depth && !refs && !rw && !locks);
    }
    outprint("PASS RAM vgatext -> NPE -> VT-d 39/48-bit -> LKPI accept + dormant -> STOP -> 3072 unchanged words and 9 negative routes\\n");
    return 0;
}
'''
(out/'test.c').write_text(g)
