#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux x86_64. Arguments: TL09 base, staged A0/A1, optional "before".
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 LC_ALL=C
here=$(dirname "$(realpath "$0")")
headers=$(realpath "$1")/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate
tree=$(realpath "$2")
cfg=()
case ${3:-after} in before) cfg=(-DBEFORE);; after) ;; *) exit 2;; esac
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$out"
set -- "$tree" "$headers" linuxkpi
source <(sed '/^res=0/,$d' "$headers/../syntax.sh")
# Keep the real device admission, lifetime state and LinuxKPI types.
sed '/^#include "sends.inc"/,$d' "$here/../../tl09/active/fixture.c" > prefix.inc
python3 -IB - "$i/gt" <<'PY'
import hashlib
from pathlib import Path
import sys
gt = Path(sys.argv[1])
def bodies(path, *names):
    src = (gt/path).read_text()
    result = []
    for name in names:
        if src.count('\n' + name) != 1:
            raise ValueError(name)
        start = src.index('\n' + name)
        end = src.index('\n}', start) + 2
        result.append(src[start:end] + (';' if name.endswith('{') else '') + '\n')
    return ''.join(result)

code = bodies('intel_gt_requests.c',
    'static bool add_retire(', 'void intel_engine_add_retire(')
code += bodies('intel_execlists_submission.c',
    'static void\ncopy_ports(', 'static inline void execlists_schedule_out(',
    'static struct i915_request **\nprocess_csb(', 'static void post_process_csb(',
    'static void execlists_submit_ports(', 'static void execlists_submission_tasklet(',
    'static void __execlists_kick(', 'static void execlists_submit_request(')
code += bodies('uc/intel_guc_submission.c',
    'static void guc_submission_tasklet(', 'static void guc_enable_busyness_worker(',
    'static void guc_timestamp_ping(')
code += bodies('uc/intel_guc_ct.c',
    'static inline struct intel_guc *ct_to_guc(', 'struct ct_request {',
    'static u32 ct_get_next_fence(', 'static int ct_write(',
    'int intel_guc_ct_send_nb_epoch(', 'static int ct_send(')
if 'static bool check3_workers_idle(' in (gt.parent/'i915n_check3.inc').read_text():
    code += bodies('../i915n_check3.inc','static bool check3_workers_idle(')
    code += '#define HAVE_CHECK3_WORKERS 1\n'
print('scheduler bodies SHA256', hashlib.sha256(code.encode()).hexdigest())
Path('scheduler.inc').write_text(code)
PY
gcc "${base[@]:1}" "${end[@]}" "${cfg[@]}" -DAFTER -mcmodel=small -fno-pie \
    -ffunction-sections -fdata-sections -fsanitize=undefined,address \
    -fno-sanitize-recover=all --param=asan-globals=0 \
    -Wno-format -Wno-unused-variable -Wno-unused-value -Wno-parentheses \
    -DI915 '-DKBUILD_MODNAME="i915"' '-DKBUILD_BASENAME="i915_driver"' \
    -I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$i" \
    -I"$u/illumos" -I"$out" -include "$u/config.h" "$here/scheduler.c" \
    -no-pie -Wl,--gc-sections -o exercise
timeout 15s ./exercise
