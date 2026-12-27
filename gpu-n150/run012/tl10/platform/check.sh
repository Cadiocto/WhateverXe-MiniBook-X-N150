#!/bin/bash
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath "$2")/retire
sed '/^extern const void \*host_setup(/,$d' "$out/ram.c" > "$out/test.c"
python3 -IB "$v/locks.py" "$out/test.c"
echo '#define npe_ops po' >> "$out/test.c"
echo 'struct dev_ops *ddi_get_driver(dev_info_t *d){return ((struct dev_info*)d)->devi_ops;}' >> "$out/test.c"
echo 'int' >> "$out/test.c"
sed -n '/^npe_display_transfer(/,/^}/p' "$out/npe.i" >> "$out/test.c"
if [[ ${3:-} == before-root ]]; then echo "#define BEFORE_ROOT" >> "$out/test.c"; fi
if [[ ${3:-} == before-late ]]; then echo "#define BEFORE_LATE" >> "$out/test.c"; fi
if [[ ${3:-} == before-root || ${3:-} == before-watermark ]]; then echo "#define BEFORE_WATERMARK" >> "$out/test.c"; fi
cat "$v/transfer.c" >> "$out/test.c"
bash "$v/link.sh" "$root" "$out" "$v/recipient.c"
