#!/usr/bin/env bash
# Compare independent user and kernel objects. Never link the two ABIs.
set -euo pipefail
export LC_ALL=C
[[ $# == 2 ]]
c=$(realpath "$1/control/client.o")
cd "$2"
npe=retire/npe.o
dvma=retire/immu_dvma.o
nm -g "$npe" | grep -E ' T npe_display_transfer$| U i_ddi_npe_offer_v1$' | awk 'END {exit NR!=2}'
nm -g "$dvma" | grep -E ' T i_ddi_npe_(offer_v1|retire_v2|bar_v1)$' | awk 'END {exit NR!=3}'
for a in A0 A1; do
    pci=$a/linuxkpi/uts/common/io/linuxkpi/src/lkpi_pci.o
    nm -g "$pci" | grep -E ' T (lkpi_npe_(accept|prepare|cancel)|lkpi_pci_stop_begin)$| U i_ddi_npe_retire_v2$' | awk 'END {exit NR!=5}'
    imports=$(nm -u "$c" | awk '$2 ~ /^first_/ {print $2}' | sort)
    exports=$(nm -g --defined-only "$npe" "$dvma" "$pci" | awk 'NF==3 {print $3}' | sort -u)
    missing=$(comm -23 <(echo "$imports") <(echo "$exports"))
    [[ -n "$exports" && "$imports" == "$missing" && $(wc -l <<< "$missing") == 5 ]]
    sha256sum "$npe" "$dvma" "$pci"
    printf "%s kernel does not export client providers\n%s\n" "$a" "$missing"
done
