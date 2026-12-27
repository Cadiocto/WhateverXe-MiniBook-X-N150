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
cat "$here/post-owner.c" >> "$out/test.c"
bash "$v/link.sh" "$r/view" "$out" "$v/recipient.c"
