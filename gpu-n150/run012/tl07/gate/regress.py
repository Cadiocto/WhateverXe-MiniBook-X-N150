"""Inject RAM-only input changes into TL06's real A0/A1 + Gate test."""
import pathlib
import subprocess as sp
import sys

platform, path = map(lambda x: pathlib.Path(x).resolve(),sys.argv[1:3])
before = {'before':1, 'after':0}[sys.argv[3]]
test = (platform / 'ram.c').read_text()

def edit(a, b):
    global test
    assert test.count(a) == 1, a
    test = test.replace(a, b)

edit('static int mode,', 'static int mmio;\nstatic int mode,')
for size in ('32', '64'):
    header = f'immu_regs_get{size}(immu_t *u, uint_t r) {{'
    edit(header, header + ' mmio++;')
edit('int main(void)', r"""
/* Exercise only the target slot and the completion word. No events
 * or successful receipts are added to the kernel under test. */
static uint32_t other_word[256] __attribute__((aligned(4096))) = { 2 };
static void mutate(unsigned which)
{
    switch (which) {
    case 0: ce.lo ^= 1; break;                 /* wrong Present bit */
    case 1: ce.hi ^= 0x100; break;             /* DID */
    case 2: ce.lo ^= 0x2000; break;            /* ASR */
    case 3: roots[0].lo |= 2; break;           /* reserved root flags */
    case 4: ce.hi ^= 1; break;                 /* adjusted guest width */
    case 5: roots[0].hi = 1; break;
    case 6: ce.lo |= 4; break;                 /* translation type */
    case 7: ce.hi &= ~0x10ULL; break;          /* software init tag */
    case 8: status[0] = 1; break;              /* WAIT pending */
    case 9: status[0] = 3; break;              /* WAIT unexpected */
    case 10: q.qinv_sync.qinv_mem_paddr = 0xa000; break;
    case 11: q.qinv_sync.qinv_mem_vaddr += 4; break;
    case 12: q.qinv_sync.qinv_mem_vaddr = (void *)other_word; break;
    default: CHECK(0);
    }
}
int main(void)""")
edit('for(int i=0;i<=36;i++) {', f'enum {{ old = {before} }};\n'
     '    int admissions = 0, releases = 0;\n'
     '    for(int i=0;i<=57;i++) {\n        roots[0].hi = 0;')
s='        if(i==31)dom.dom_maptype=IMMU_MAPTYPE_UNITY;'
edit(s, r"""        if (i>=37 && i<45) {
            mutate(i-37);
            int reads = mmio;
            CHECK((step(23,0)==0)==old && !posts && mmio==reads);
            CHECK(co.devo_refcnt==1+old && po.devo_refcnt==1+old);
            CHECK(parent.devi_ref==1+old && dev.devi_ref==1+old);
            admissions++;
            continue;
        }
""" + s)
s='        if(i==35){unit.immu_audit_fault=16; CHECK(step(23,5)&&a->na_quarantine);continue;}'
edit(s, r"""        if (i>=45) {
            mutate(i-45);
            int reads = mmio;
            CHECK((step(23,5)==0)==old && posts==1 && mmio==reads);
            CHECK(a->na_quarantine==!old && receipt==(old?23:0));
            CHECK(co.devo_refcnt==2 && po.devo_refcnt==2);
            CHECK(parent.devi_ref==2 && dev.devi_ref==2);
            CHECK(step(23,5) && !receipt && posts==1 && mmio==reads);
            releases++;
            continue;
        }
""" + s)
edit('    outprint("Gate v2:', r"""    CHECK(admissions==8 && releases==13);
    outprint("%s 8 admission and 13 post-DRAIN mutations, no MMIO in op 0/5\n",
        old ? "REPRODUCED: old path accepted" : "FIXED: vetoed");
    outprint("Gate v2:""")
# ram.py writes the combined translation unit to its output directory.
fixture = path / 'test'
fixture.mkdir(exist_ok=True)
(fixture / 'ram.py').write_bytes((platform / 'ram.py').read_bytes())
(fixture / 'ram.c').write_text(test)
sp.run([sys.executable,'-IB',fixture/'ram.py',path], check=True)
