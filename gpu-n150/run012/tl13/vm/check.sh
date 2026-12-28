#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?A0/A1 staged directory}")
i="$root/usr/src/contrib/linux/drivers/gpu/drm/i915"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 -IB - "$i" "$t" <<'PY'
from pathlib import Path
import sys
src,t=map(Path,sys.argv[1:])
vma=(src/'i915_vma.c').read_text()
header=(src/'i915_vma.h').read_text()
execbuf=(src/'gem/i915_gem_execbuffer.c').read_text()
def extract(s,entry):
    if s.count('\n'+entry)!=1:
        raise ValueError(entry)
    start=s.index('\n'+entry)
    return s[start:s.index('\n}',start)+2]+'\n'
def macro(file,symbol):
    line,=[l for l in (src/file).read_text().splitlines() if l.startswith('#define') and l.split()[1]==symbol]
    return line+'\n'
unit=''.join(macro('i915_vma_types.h',key) for key in ('I915_VMA_PIN_MASK',
    'I915_VMA_OVERFLOW','I915_VMA_GLOBAL_BIND_BIT','I915_VMA_LOCAL_BIND_BIT',
    'I915_VMA_GLOBAL_BIND','I915_VMA_LOCAL_BIND','I915_VMA_BIND_MASK',
    'I915_VMA_ERROR_BIT','I915_VMA_ERROR'))
unit+=macro('i915_gem_gtt.h','PIN_VALIDATE')+macro('i915_gem_gtt.h','PIN_USER')
unit+=macro('gem/i915_gem_execbuffer.c','__EXEC_OBJECT_HAS_PIN')
unit+=macro('i915n_check3.h','I915N_CHECK3_MAX_OBJECTS')
unit+=extract(vma,'static bool try_qad_pin(')
for name in ['int i915_vma_pin_count','bool i915_vma_is_pinned','void __i915_vma_unpin','void i915_vma_unpin']:
    unit+=extract(header,'static inline '+name+'(')
for fn in ['eb_pin_vma(', 'static int eb_reserve(']:
    if 'PIN_VALIDATE' not in extract(execbuf,fn):
        raise ValueError('revisit PIN_VALIDATE')
if 'struct i915n_exec_pins {' in execbuf:
    a=execbuf.index('struct i915n_exec_pins {')
    unit+=execbuf[a:execbuf.index('#endif',a)]
    order=['ww_acquire_done(&eb.ww.ctx);','err = i915n_exec_hold(&eb, &i915n_pins);',
           'err = i915n_check3_capture(&eb);','err = eb_submit(&eb);',
           'err_request:', 'i915n_exec_drop(&i915n_pins);', 'eb_requests_get(&eb);']
    pos=[execbuf.index(token) for token in order]
    if pos!=sorted(pos) or execbuf[pos[1]:pos[4]].count('goto err_request;')!=3:
        raise ValueError('pin lifetime')
    unit+='#define PRIVATE_PINS\n'
(t/'logic.inc').write_text(unit)
PY
gcc -Wall -Wextra -Werror -O1 -std=gnu11 -I"$t" -fsanitize=address,undefined \
    -fno-sanitize-recover=all -no-pie "$d/pins.c" -o "$t/check"
"$t/check" "${2:-after}"
