#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Supplemental Linux symbol checks. Run after tl10/verify-links.sh.
set -euo pipefail
export LC_ALL=C
[[ $# == 3 ]] || { echo 'Usage: bash 05-ABI.sh STOCK PAIRED INTEGRATION_TESTS' >&2; exit 2; }
stock=$(realpath "$1")
paired=$(realpath "$2")
tests=$(realpath "$3")
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
# Parse every symbol before deciding. Missing files or failed nm are fatal.
inspect() {
    nm -g "$1" > "$tmp/nm"
    test -s "$tmp/nm"
}
one() {
    awk -v sym="$1" -v kind="$2" '
        $NF==sym { count++; if ($(NF-1)==kind) good++ }
        END { if (count!=1 || good!=1) { print "expected exactly one",kind,sym; exit 1 } }
    ' "$tmp/nm"
}
provider=i_ddi_npe_buffer_v1
entry=lkpi_npe_dormant
inspect "$tests/gate/retire/immu_dvma.o"
one "$provider" T
inspect "$tests/gate/retire/gate-with-npe.o"
one "$provider" T
for a in A0 A1; do
    inspect "$stock/$a/linuxkpi.host.o"
    if grep -E '[[:space:]](lkpi_npe_dormant|i_ddi_npe_buffer_v1)$' "$tmp/nm"; then
        echo "Unexpected TL11 private symbol in stock $a" >&2
        exit 1
    fi
    inspect "$paired/$a/linuxkpi.host.o"
    one "$entry" T
    one "$provider" U
    inspect "$tests/gate/$a/linuxkpi/uts/common/io/linuxkpi/src/lkpi_pci.o"
    one "$entry" T
    one "$provider" U
    inspect "$tests/gate/$a-combined.o"
    one "$entry" T
    one "$provider" T
    echo "$a: TL11 dormant and buffer symbols consistent on Linux"
done
