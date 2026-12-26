#!/bin/bash
set -euo pipefail
t=$(realpath "$1"); d=$(realpath "$2"); dev=$(realpath "$3"); out=$(realpath -m "$4")
mode=${5:-retire}
s="$t/wip/immu/compile.sh"
case "$mode" in
retire) bash -ec "$(sed 's/-DIMMU_PCI_CONTEXT_AUDIT);;$/-DIMMU_PCI_CONTEXT_AUDIT -DIMMU_NPE_RETIRE);;/' "$s")" "$s" "$d/r/work/r/gate/headers" "$d/result/wip/gate" "$dev/gate" "$out" paired;;
*) bash "$s" "$d/r/work/r/gate/headers" "$d/result/wip/gate" "$dev/gate" "$out" "$mode";;
esac
