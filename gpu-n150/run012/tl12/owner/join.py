"""Join the compiled owner to the existing instrumented C fixture."""
from pathlib import Path
import sys
base = Path(__file__).parent
console, out = map(Path, sys.argv[1:])

def change(s, before, after):
    assert s.count(before) == 1, before
    return s.replace(before, after)

# Reuse driver registration, CLAIM and removal from the common TL11 fixture.
# Only the fake driver's expected owner pointer changes for the new cases.
peer = (out/'peer.c').read_text()
peer = change(peer, 'i915n_check3_owner *const control =', 'i915n_check3_owner *control =')
a = peer.index('    struct pci_dev *d=', peer.index('int run_probe('))
b = peer.index('    CHECK_ACTIVE(!lkpi_npe_data_alloc', a)
peer += '''
void owner_setup(int which, const struct i915n_check3_owner *ops) {
''' + peer[a:b] + '''
    control = ops;
}
int owner_visit(struct dma_resv *r, uint64_t bus, size_t count) {
    return consume(&drm, r, bus, count);
}
int owner_removed(void) { return removed; }
void owner_end(void) {
    CHECK_ACTIVE(end_before_remove(&drm,stage.gen)==-EBUSY);
    CHECK_ACTIVE(!removed && stage.submit_gate==3 && !stage.reported);
}
int owner_receipt(struct lkpi_npe_stage *s, const void *console, unsigned op,
    uint64_t serial, void *io, size_t size) {
    return lkpi_npe_receipt_v1(s,console,op,serial,io,size);
}
'''
(out/'peer.c').write_text(peer)

private = (console/'private.i').read_text()
owner = private[private.rindex('struct drm_file;'):]
assert 'vgatext_npe_check3(' in owner
video = (out/'video.c').read_text()
video = change(video, 'CHECK(n == 1000);', 'CHECK(n > 0);')
a = video.index('int video(')
video = video[:a] + '#define lkpi_npe_receipt_v1 mock_vgt_receipt\n' + owner + (base/'ram.c').read_text() + video[a:]
video = change(video, 'int e = vgatext_npe_transfer(DIP, p, 3, result);',
    '''int e = owner_case ? owner_run(p,stage) : vgatext_npe_transfer(DIP, p, 3, result);''')
(out/'video.c').write_text(video)

test = (out/'test.c').read_text()
# chain.py omits isolation's switch. Reinstall only the owner inputs.
test = change(test, '    return video(&panel, fixture((void*)&dev,0), &retained);',
    """    switch (test) {
    case 18: id.imd_domain=&shared;break;
    case 24: panel.display.fabric.cookie=&co;break;
    case 30: unit.immu_offer=&po;break;
    case 31: shared.dom_maptype=IMMU_MAPTYPE_XLATE;break;
    case 37: id.imd_dvma_flags=0;break;
    }
    return video(&panel, fixture((void*)&dev,0), &retained);""")
test = change(test, '    if (scenario == 13 && kind == 1) --s->completed;',
    """    extern int owner_case;
    if (!boot && owner_case >= 26 && owner_case <= 33) {
        unsigned failure = owner_case - 26;
        if (kind == 1 + failure%2) {
            switch (failure/2) {
            case 0: --s->completed; break;
            case 1: --s->gen; break;
            case 2: s->serial = 9; break;
            case 3: s->origin = s->owner; break;
            }
        }
    }
    if (scenario == 13 && kind == 1) --s->completed;""")
a = test.rindex('    return 0;\n}')
test = test[:a] + (base/'cases.inc').read_text() + test[a:]
(out/'test.c').write_text(test)

# A receiver after owner return, independent of the now removed DRM file.
for label in ('A0','A1'):
    with (out/label/'end-remove.c').open('a') as f:
        f.write((base/'owner-receive.inc').read_text())
