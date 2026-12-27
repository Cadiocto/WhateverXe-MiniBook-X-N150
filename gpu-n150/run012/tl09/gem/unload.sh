#!/bin/bash
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0
v=$(dirname "$(realpath "$0")")
d=$(realpath "$1")
cd "$d"
# Keep the Gate types and the actual functions. Discard unrelated code.
{ sed "/^devmap_unload(devmap_cookie_t dhp,/q" sunddi.i; echo "void *"; sed -n "/^i_ddi_npe_map_as_v1(void [*]cookie)/,\$p" sunddi.i; gcc -P -E -DSTANDALONE_TEST "$v/unload.c"; } > test-unload.i
gcc -std=gnu99 -fno-builtin -no-pie -ffunction-sections -fdata-sections -w -O1 -fsanitize=undefined,address --param=asan-globals=0 -fno-sanitize-recover=all -Wl,--gc-sections test-unload.i -o test-unload
timeout 10 ./test-unload
echo 'PASS AS writer and exact piece, 16 refusals including contention, softlock and unload error'
