"""Check the console's C declarations against the two staged source trees."""
from pathlib import Path
import re, subprocess, sys

src, private = map(Path, sys.argv[1:])
gpu = src / 'contrib/linux/drivers/gpu/drm/i915'
lkpi = (src / 'uts/common/io/linuxkpi/include/linux/pci.h').read_text()
console = private.read_text()
a = console.rindex('struct drm_file;')
b = console.index('struct vgt_check3_result {', a)
unit = '''#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef struct dev_info dev_info_t;
struct lkpi_npe_stage;
''' + console[a:b]

def record(path, name):
    s = path.read_text()
    i = s.index('struct '+name+' {')
    return s[i:s.index('};', i)+2].replace('struct '+name+' {', 'struct driver_'+name+' {')

for path, name, fields in [
    ('check3_abi.h', 'n150_c3_grant', 'owner generation context domain console device segment bdf vendor product subvendor subproduct revision flags'),
    ('i915n_check3.h', 'i915n_check3_owner', 'begin valid arm verify observe')]:
    unit += record(gpu/path, name)+'\n'
    x, y = 'struct '+name, 'struct driver_'+name
    unit += f'_Static_assert(sizeof({x})==sizeof({y}),"{name}");\n'
    for k in fields.split():
        unit += f'_Static_assert(offsetof({x},{k})==offsetof({y},{k}),"{k}");\n'
        unit += f'_Static_assert(__builtin_types_compatible_p(__typeof__((({x}*)0)->{k}), __typeof__((({y}*)0)->{k})), "{k}");\n'
for k in ('data_alloc', 'data_discard', 'probe_check3', 'submit', 'shutdown', 'receipt_v1'):
    match = re.findall(r'extern int lkpi_npe_'+k+r'\([^;]+;', lkpi)
    if k=='receipt_v1' and not match:
        print('TL11 baseline, receipt boundary mocked', flush=True)
        continue
    assert len(match)==1, k
    unit += match[0]+'\n'
subprocess.run(['gcc', '-Werror', '-m64', '-std=gnu11', '-fsyntax-only', '-x', 'c', '-'],
               input=unit, text=True, check=True)
print('PASS', src.parents[1].name, 'owner C signatures, offsets, grant and LinuxKPI declarations')
