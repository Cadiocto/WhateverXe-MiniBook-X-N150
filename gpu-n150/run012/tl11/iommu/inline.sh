#!/bin/bash
# Linux reproducer of c893's compiler policy for the inlining diagnostic.
# Arguments: tests/gate/retire, console test output, NEW directory.
# No driver or Gate compiler flags are changed by this test.
set -euo pipefail
export LC_ALL=C
gate=$(realpath "$1")
console=$(realpath "$2")
out=$(realpath -m "$3")
mkdir "$out"
cd "$out"
flags=(-Werror -Winline -O2 -finline -fno-inline-functions
    -fno-strict-aliasing -fno-unit-at-a-time -fno-optimize-sibling-calls
    -fno-inline-small-functions -fno-inline-functions-called-once
    -fno-ipa-cp -fno-ipa-icf -fno-reorder-functions
    -fno-reorder-blocks-and-partition -fno-aggressive-loop-optimizations
    --param=max-inline-insns-single=450 -fno-shrink-wrap
    -mindirect-branch=thunk-extern -mindirect-branch-register
    -fno-asynchronous-unwind-tables -mno-red-zone -mno-mmx -mno-sse
    -fno-pie -ffreestanding -fno-builtin -std=gnu99 -mcmodel=kernel)
gcc --version | head -1
for source in "$gate/immu_dvma.i" "$gate/immu_qinv.i" "$gate/pcie.i" "$console/private.i"; do
    gcc "${flags[@]}" -c "$source" -o "$(basename "$source").o"
    echo "PASS Linux -Winline -Werror $(basename "$source")"
done
# Different compilers have different cost estimates. A quick positive
# compile alone does not establish that the previous defect was reproduced.
python3 -IB - "$gate/immu_dvma.i" <<'PY'
from pathlib import Path
import sys
s = Path(sys.argv[1]).read_text()
k = "static boolean_t\nimmu_audit_context_locked("
assert s.count(k) == 1
Path("old.i").write_text(s.replace(k, k.replace("static ", "static inline ")))
PY
if gcc "${flags[@]}" -c old.i -o old.o > old.log 2>&1; then
    echo "OLD DIAGNOSTIC NOT REPRODUCED by this Linux compiler"
else
    grep 'inlining failed.*immu_audit_context_locked.*Werror=inline' old.log
    echo "PASS previous -Werror=inline reproduced by reverting the keyword"
fi
