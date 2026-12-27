#!/usr/bin/env bash
# $1 = TL10 project, $2 = completed TL10 check output, $3 = new directory
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0
v=$(realpath "$1")/gpu-n150/run012/tl10/platform
r=$(realpath "$2")
out=$(realpath -m "$3")
here=$(dirname "$(realpath "$0")")
mkdir "$out"
g="$r/tests/gate/retire"
sed '/^extern const void \*host_setup(/,$d' "$g/ram.c" > "$out/test.c"
python3 -IB "$v/locks.py" "$out/test.c"
echo '#define npe_ops po' >> "$out/test.c"
echo 'struct dev_ops *ddi_get_driver(dev_info_t *d){return ((struct dev_info*)d)->devi_ops;}' >> "$out/test.c"
echo 'int' >> "$out/test.c"
sed -n '/^npe_display_transfer(/,/^}/p' "$g/npe.i" >> "$out/test.c"
sed '/^int main(void)/,$d' "$v/transfer.c" >> "$out/test.c"
for f in pgtable_alloc pgtable_zero pgtable_free PTE_set_one PDE_set_one dvma_alloc dvma_free; do
    sed -n "/^$f(/,/^}/p" "$g/immu_dvma.i" > "$out/$f"
    test -s "$out/$f"
    grep -B1 "^$f(" "$g/immu_dvma.i" | head -1 >> "$out/test.c"
    cat "$out/$f" >> "$out/test.c"
done
cat "$here/ram.c" >> "$out/test.c"
if [[ ${4:-} == before ]]; then
    cat "$here/before.c" >> "$out/test.c"
else
    sed -n "/^immu_payload_destroy(/,/^}/p" "$g/immu_dvma.i" > "$out/destroy"
    test -s "$out/destroy"
    echo "static void" >> "$out/test.c"
    cat "$out/destroy" >> "$out/test.c"
    for helper in immu_payload_data immu_payload_release immu_payload_exchange; do
        echo "static int" >> "$out/test.c"
        sed -n "/^$helper(/,/^}/p" "$g/immu_dvma.i" >> "$out/test.c"
    done
    cat "$here/../iommu/ddi.c" >> "$out/test.c"
    echo "int" >> "$out/test.c"
    sed -n "/^i_ddi_npe_buffer_v1(/,/^}/p" "$g/immu_dvma.i" >> "$out/test.c"
    echo int >> "$out/test.c"
    sed -n "/^i_ddi_npe_data_v1(/,/^}/p" "$g/immu_dvma.i" >> "$out/test.c"
    echo int >> "$out/test.c"
    sed -n "/^i_ddi_npe_view_v1(/,/^}/p" "$g/immu_dvma.i" >> "$out/test.c"
    cat "$here/after.c" >> "$out/test.c"
fi
if [[ ${4:-} == before ]]; then
    bash "$v/link.sh" "$r/view" "$out" "$v/recipient.c"
else
    cp "$v/recipient.c" "$out/peer.c"
    cat >> "$out/peer.c" <<'END'
int dormant(uint32_t *p, size_t count) {
    return lkpi_npe_dormant(&stage,p,count);
}
END
    bash "$v/link.sh" "$r/view" "$out" "$out/peer.c"
fi
