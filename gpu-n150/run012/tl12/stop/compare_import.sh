#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Compare the same two PCI objects before and after the kernel DDI repair.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
v=$(realpath "$here/../../tl11")
gate=$(realpath -e "$1")
before=$(realpath -e "$2")
after=$(realpath -e "$3")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
file=usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c
map="$gate/usr/src/uts/common/mapfiles/ddi.mapfile"
grep -Eq '^[[:space:]]*bcmp[[:space:]]+.*EXTERN' "$map"
if grep -Eq '^[[:space:]]*memcmp[[:space:]]' "$map"; then exit 1; fi
for tree in A0 A1; do
    cmp "$before/$tree/$file" "$after/$tree/$file"
    for src in "$before" "$after"; do
        o="$tree.o"
        bash "$v/linux/compile.sh" "$src/$tree" "$gate" linuxkpi "$src/$tree/$file" "$o" linuxkpi paired
        nm -u "$o" | awk '{print $NF}' | sort -u >imports
        grep -qx bcmp imports
        if [[ "$src" == "$before" ]]; then
            grep -qx memcmp imports
            grep -vx memcmp imports >required
        else
            cmp required imports
        fi
    done
    printf '%s: removed only memcmp from undefined imports, %d remain, bcmp in pinned ddi.mapfile.\n' \
        "$tree" "$(wc -l < imports)"
done
# Exercise the exact kernel branch in the CPU receipt matrix. The normal
# user build uses libc separately, never those kernel defines.
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -fno-builtin -pthread -include stdint.h -include sys/ioctl.h -D_KERNEL -D__illumos__ \
    -I"$v/first" "$here/matrix.c" -o matrix
./matrix > ram
cmp ram "$here/../evidence/stop-linux.txt"
echo '14/14 receipt scenarios on the DDI comparison branch (RAM only).'
