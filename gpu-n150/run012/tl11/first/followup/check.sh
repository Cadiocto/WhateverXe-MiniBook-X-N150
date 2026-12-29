#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Exercise the exact i915 helpers against the staged kernel UAPI on Linux.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?pass staged A0 or A1}" && pwd)
[[ $# == 1 || $# == 2 ]]
record=()
if [[ $# == 2 ]]; then record=("$(realpath -e "$2")"); fi
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
git init -q
i=usr/src/contrib/linux/drivers/gpu/drm/i915
mkdir -p "$i/gem" linux
# Older amd64 Linux UAPI packages predate linux/bits.h. drm_mode.h
# includes it for its ARGB64 macros. Keep all i915 types from the tree.
if ! printf '#include <linux/bits.h>\n' | "${CC:-cc}" -E -x c - >/dev/null 2>&1; then
    cat >linux/bits.h <<'HDR'
#ifndef _LINUX_BITS_H
#define _LINUX_BITS_H
#include <limits.h>
#define __GENMASK(h,l) ((~0UL << (l)) & (~0UL >> (sizeof(long)*CHAR_BIT-1-(h))))
#define __GENMASK_ULL(h,l) ((~0ULL << (l)) & (~0ULL >> (sizeof(long long)*CHAR_BIT-1-(h))))
_Static_assert(__GENMASK(15,0) == 65535 && __GENMASK_ULL(63,32) == 0xffffffff00000000ULL, "bit ranges");
#endif
HDR
fi
cp "$src/$i"/{i915n_binding.inc,i915n_guard.inc,i915n_iris.inc,i915n_iris_ref.inc,i915n_check3.h,i915n_check3.inc,i915n_exec.inc,check3_abi.h,check3_session.h} "$i/"
cp "$src/$i/gem/i915_gem_execbuffer.c" "$i/gem/"
# Prove the nested TL11 patch against its own context, then put the
# exact staged execbuffer back before extracting and running the test.
pages="$here/../../../tl13/vm/pages.diff"
if grep -q 'eb.i915n_pages = kcalloc(' "$i/gem/i915_gem_execbuffer.c"; then
    git apply -R "$pages"
else
    pages=
fi
if ! git apply -R --check "$here/exec.diff" 2>/dev/null; then
    git apply --whitespace=error-all "$here/exec.diff"
fi
git apply -R --check "$here/exec.diff"
if [[ -n $pages ]]; then
    git apply --whitespace=error-all "$pages"
    cmp "$src/$i/gem/i915_gem_execbuffer.c" "$i/gem/i915_gem_execbuffer.c"
fi
# The host shim supplies only primitive types and outside collaborators.
printf 'struct mutex { int held; };\n' >linux/mutex.h
python3 -IB - "$i" <<'PY'
from pathlib import Path
import re,sys
d=Path(sys.argv[1])
s=(d/'gem/i915_gem_execbuffer.c').read_text()
a=(d/'i915n_check3.inc').read_text()
b=(d/'i915n_exec.inc').read_text()
def fn(s,name):
    x=re.findall(r'^static (?:bool|int) '+name+r'\(.*?^\}',s,re.M|re.S)
    assert len(x)==1, name
    return x[0]+'\n'
for first,second in [
    ('i915n_check3_preemit(eb, rq, batch, batch_len)', 'err = rq->context->engine->emit_bb_start(rq,'),
    ('i915n_check3_claim(&eb)', 'eb_select_engine(&eb)'),
    ('eb_select_engine(&eb)', 'eb_relocate_parse(&eb)'),
    ('i915n_check3_capture(&eb)', 'eb_submit(&eb)'),
    ('i915_request_set_error_once(rq, -EIO)', '__i915_request_commit(rq)')]:
    assert s.index(first)<s.index(second)
Path('extracted.h').write_text(fn(s,'add_fence_array')+
    '#include "i915n_guard.inc"\n'+fn(b,'i915n_check3_claim')+fn(b,'i915n_check3_capture')+
    ''.join(fn(a,n) for n in ('check3_current','check3_job','check3_readback_valid','check3_retired','check3_collect')))
PY
"${CC:-cc}" -std=gnu11 -O1 -g -Wall -Wextra -Werror -fno-omit-frame-pointer \
    -fsanitize=undefined -fno-sanitize-recover=all -I. -I"$i" \
    -I"$src/usr/src/contrib/linux/include/uapi/drm" "$here/unit.c" -o unit
timeout 15s ./unit "${record[@]}"
