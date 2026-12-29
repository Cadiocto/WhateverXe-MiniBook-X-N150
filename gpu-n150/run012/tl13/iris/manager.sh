#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
here=$(dirname "$(realpath "$0")")
repo=$(realpath -e "$1")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
pin=b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae
file=src/gallium/drivers/iris/iris_bufmgr.c
cd "$t"
git -C "$repo" archive "$pin" "$file" src/util/os_file.c | tar -xf -
sed -n '/^os_same_file_description(int fd1, int fd2)$/,/^}/p' src/util/os_file.c > description.inc
sed -i '1i static int' description.inc
probe() {
    sed -n '/^iris_bufmgr_get_for_fd(int fd, bool bo_reuse)$/,/^}/p' "$file" > lookup.inc
    sed -i '1i struct iris_bufmgr *' lookup.inc
    gcc -I. -O1 -Wall -Wextra -Werror -fno-omit-frame-pointer -fno-pie -no-pie \
        -fsanitize=address,undefined -fno-sanitize-recover=all "$@" "$here/manager.c" -o probe
    ./probe
}
probe -DBEFORE
if [[ ${2:-} == before ]]; then exit 0; fi
git apply --include="$file" --whitespace=error-all "$here/../../tl11/first/mesa-26.2.7.diff"
probe
