"""Recompute the display gap using pinned Linux sources and both port TU lists."""
from pathlib import Path
import hashlib
import json
import re
import sys

DRM = 'drivers/gpu/drm/'
I915 = DRM+'i915/'
D = I915+'display/'
C = 'usr/src/contrib/linux/'
P = 'usr/src/uts/intel/io/i915n/'
H = 'usr/src/uts/common/io/linuxkpi/include/drm/drm_mipi_dsi.h'
UNITS = ('icl_dsi','intel_dsi','intel_dsi_vbt','intel_dsi_dcs_backlight')
TARGETS = ('icl_dsi_init','intel_dsi_dcs_init_backlight_funcs','mipi_dsi_compression_mode',
           'mipi_dsi_picture_parameter_set','i915_illumos_opregion_vbt','intel_bios_is_dsi_present')


def require(ok, label):
    if not ok:
        raise ValueError(label)


def symbols(path):
    sizes = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields)==8 and fields[-1] in TARGETS and fields[3:5]==['FUNC','GLOBAL']:
            require(fields[-2]!='UND' and fields[-1] not in sizes,'definition')
            sizes[fields[-1]]=int(fields[2])
    require(set(sizes)==set(TARGETS),'ELF functions')
    return sizes


def audit(linux, port, elf):
    pins = json.loads((Path(__file__).resolve().parents[1]/'ci/pins.json').read_text())
    inputs = {}
    def read(repo,path):
        upstream = repo=='linux'
        b = ((linux/Path(path).name) if upstream else (port/path)).read_bytes()
        owner = 'torvalds/linux' if upstream else 'isoriano1968/illumos-drm'
        url = 'https://github.com/'+owner+'/blob/'+pins[repo]+'/'+path
        inputs[url] = dict(lines=len(b.splitlines()),sha256=hashlib.sha256(b).hexdigest(),
            blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
        return b.decode()

    make = read('linux',I915+'Makefile')
    compat = read('drm',H)
    require('GPL-2.0-only' in read('linux','include/drm/drm_mipi_dsi.h').splitlines()[0],
            'reassess header')
    bus = read('linux',DRM+'drm_mipi_dsi.c')
    require('mipi_dsi_create_packet(' in bus,'bus')
    for f in ('intel_bios.c','intel_vbt_defs.h'):
        read('linux',D+f)
    for f in ('intel_bios.c','intel_ddi.c','intel_display_device.c','intel_backlight.c'):
        read('drm',C+D+f)
    for f in ('i915_excluded.c','i915_illumos_vbt.c'):
        read('drm',P+'illumos/'+f)
    read('drm',C+I915+'i915_pci.c')
    read('drm','usr/src/tools/build/tus.sh')
    def paths(name):
        return [s for s in read('drm',P+name).splitlines() if s and not s.startswith('#')]
    base = paths('tus.txt')
    display = list(base)
    for line in paths('display-tus.txt'):
        if line.startswith('-'):
            display.remove(line[1:])
        else:
            display.append(line)
    require(len(display)==len(set(display)) and len(base)==len(set(base)),'duplicate unit')
    require({'illumos/i915_excluded.c','illumos/i915_illumos_vbt.c','display/intel_ddi.c',
             'display/intel_bios.c','display/intel_backlight.c'} <= set(display),'inventory')
    vendor = {line.split('\t')[0] for line in read('drm',C+'SOURCES').splitlines()}
    require(DRM+'drm_mipi_dsi.c' not in vendor,'bus inventory')
    calls = set()
    counts = {}
    for name in UNITS:
        path = 'display/'+name+'.c'
        require(path[:-1]+'o' in make and path not in display+base and
                I915+path not in vendor, path)
        source = read('linux',I915+path)
        counts[name] = len(source.splitlines())
        body = re.sub(r'/\*.*?\*/|//[^\n]*','',source,flags=re.S)
        calls.update(re.findall(r'\b(mipi_dsi_\w+)\s*\(',body))
    return dict(sources=inputs,missing_units_lines=counts,linux_bus_lines=len(bus.splitlines()),
                calls=sorted(calls),only_names_in_compat=sorted(k for k in calls if k in compat),
                port_headless=len(base),port_display=len(display),control_function_bytes=symbols(elf),
                physical_transport='UNKNOWN',runtime='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
