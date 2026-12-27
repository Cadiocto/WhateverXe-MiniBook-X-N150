#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O2 -DCHECK3_QUALIFICATION -I"$src" -I"$here/../../tl06/display/rotate")
gl=(-l:libEGL.so.1 -l:libGLESv2.so.2 -ldl)
link=()
if [[ $# == 3 ]]; then
    iris=$(realpath "$3")
    nm -D --defined-only "$iris" > "$out/iris-exports"
    grep -E ' T n150_iris_check3_v1(@.*)?$' "$out/iris-exports"
    link=(-DCHECK3_LINK_IRIS "$iris" "-Wl,-rpath,$(dirname "$iris")")
fi
# No fixtures, wrappers, private kernel symbols or unresolved first_* calls.
"${cc[@]}" -fPIC -shared -Wl,-z,defs "$src/first.c" "$here/providers.c" \
    "${link[@]}" "${gl[@]}" -o "$out/qualification.so"
nm -D --defined-only "$out/qualification.so" > "$out/exports"
nm -D -u "$out/qualification.so" > "$out/undefined"
if grep -E '(__wrap_|i_ddi_|lkpi_| U first_)' "$out/undefined" "$out/exports"; then exit 1; fi
for sym in first_npe_begin first_iris_bind first_iris_submission first_rcs_retired first_npe_end; do
    [[ $(grep -c " T $sym$" "$out/exports") == 1 ]]
done
"${cc[@]}" "$here/no_context.c" "$out/qualification.so" -o "$out/no-context"
"$out/no-context"
# Isolated test executable only. No GL dispatch or real render file.
"${cc[@]}" -DCHECK3_FIXTURE -DCHECK3_LINK_IRIS -Wl,--wrap=ioctl \
    -fsanitize=undefined -fno-sanitize-recover=all "$src/first.c" \
    "$here/providers.c" "$here/transport_test.c" "${gl[@]}" -o "$out/abi-test"
for case in nominal refusal revision close copyout slab context othergem nofence swap \
    early stale rcs1 reset repeat drain busy; do
    "$out/abi-test" "$case"
done
sha256sum "$out/qualification.so"
