#!/bin/bash
# Linux only. Same four arguments as tl11/iommu/chain.sh, with a TL12
# console and a fresh output directory. No module is loaded.
set -euo pipefail
export OWNER_DIR=$(dirname "$(realpath "$0")")
chain=$OWNER_DIR/../../tl11/iommu/chain.sh
for a in A0 A1; do
    python3 -IB "$OWNER_DIR/abi.py" "$1/view/work/$a/usr/src" "$3/private.i"
done
test "$(grep -c '^bash -c ' "$chain")" = 1
bash -c "$(sed '/^bash -c /i python3 -IB "$OWNER_DIR/join.py" "$console" "$out"' "$chain")" "$chain" "$@"
