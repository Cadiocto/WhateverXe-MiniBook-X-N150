"""Cross-check the recorded successes AND the actual next build blockers."""
from pathlib import Path
import hashlib
import json
import sys
from review_components import trials, check, load

RECIPE_INPUTS = {
    'portmesa': ('developer/llvm/spirv-llvm-translator-21','developer/llvm/libclc-21',
                 'x11/library/spirv-tools'),
    'portx': ('x11/font-util','x11/library/xtrans','x11/library/libxkbfile',
              'x11/library/libxfont2','x11/library/libxcvt','x11/library/xcb-util-errors')
}


def review(initial, focus):
    early, last = trials(initial,True), trials(focus,True)
    check(load(initial/'request.json')['stage']=='R7-R01' and
          load(focus/'request.json')['stage']=='R7-F03','stage pair')
    check((initial/'component-sources.json').read_bytes()==
          (focus/'component-sources.json').read_bytes(),'common sources')
    shared = {}
    for key in ('libva','libdrm'):
        check(early[key]['objects']==last[key]['objects'],key+' ELF drift')
        shared.update({k:v['sha256'] for k,v in last[key]['objects'].items()})
    check(len(shared)==3,'library count')
    objects = last['va_x11']['objects']
    check({'libva.so.2','libdrm.so.2','libxcb-dri3.so.0'} <=
          set(objects['libva-x11.so.2']['needed']),'VA X11 imports')
    check({'libva.so.2','libva-x11.so.2','libGL.so.1'} <=
          set(objects['libva-glx.so.2']['needed']),'VA GLX imports')
    before = (focus/'packages-before.txt').read_bytes()
    check(before and before==(focus/'packages-after.txt').read_bytes(),'IPS changed')
    packages = {line.split('@')[0].split('/',3)[-1] for line in before.decode().splitlines()}
    check('developer/clang-21' in packages and 'x11/header/x11-protocols' in packages,
          'IPS list format')
    gaps = {k:[p for p in v if p not in packages] for k,v in RECIPE_INPUTS.items()}
    messages = {'media':['Found igdgmm, version 12.5.0','Found libva, version 1.22.0',
                         'fatal error: linux/types.h:',"'memalign' was not declared"],
                'mesa':['Program python3.14 found: YES','found: YES 21.1.8',
                        'ERROR: Dependency "LLVMSPIRVLib" not found'],
                'xorg':['--exact-version=1.20.2','must install font-util 1.1']}
    lines = {}
    for key,needles in messages.items():
        check(last[key]['status']=='FAIL',key+' unexpected result')
        log = (focus/('build-'+key+'.log')).read_text().splitlines()
        lines[key] = {m:next(i for i,s in enumerate(log,1) if m in s) for m in needles}
    gmm = (focus/'build-gmmlib.log').read_text().splitlines()
    units = {Path(s.split()[-1]).name.removesuffix('.o') for s in gmm
             if 'Building ' in s and ' object ' in s}
    source = load(Path(__file__).resolve().parents[1]/'evidence/run007/gmm-linux.json')
    names = {Path(k).name for k in source['units']}
    check(len(names)==42 and units<=names,'unit names')
    return dict(same_elf=shared,ips_lines=len(before.splitlines()),
                ips_sha256=hashlib.sha256(before).hexdigest(),
                selected_packages_not_listed=gaps,first_log_lines=lines,
                gmm_object_lines=len(units),linux_units_not_seen_in_progress=sorted(names-units))


if __name__=='__main__':
    print(json.dumps(review(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
