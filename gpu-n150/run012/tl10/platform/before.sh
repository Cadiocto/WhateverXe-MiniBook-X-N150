#!/bin/bash
# Linux. Run TL09 with the same device, routing and decoded BARs, no offer.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath -m "$2")
src=$v/../../tl09/platform
mkdir "$out"
bash "$src/../../tl07/gate/check.sh" "$root/inputs/tools" "$root/work" "$out/gate"
sed '/^extern const void \*host_setup(/,$d' "$out/gate/retire/ram.c" > "$out/test.c"
sed '/^int main(void)/,$d' "$src/offer.c" >>"$out/test.c"
cat >> "$out/test.c" <<'C'
int main(void) {
    init();route();
    dev.devi_npe_audit.na_dma_blocked=1;
    const void *bytes; size_t len;
    setup_bar((void*)&dev,0,&bytes,&len);
    CHECK(!run_bar() && !dev.devi_npe_audit.na_retire.nr_grant);
    CHECK(!locks && !rw && !posts && !depth && !refs && co.devo_refcnt==1 && po.devo_refcnt==1);
    outprint("Before TL10: no producer, no handoff, no publication, no pins\n");
    return 0;
}
C
bash "$v/link.sh" "$root" "$out" "$src/bar.c"
