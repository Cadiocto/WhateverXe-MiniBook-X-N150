#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C
[[ $# == 2 || $# == 3 ]]
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O2 -DCHECK3_QUALIFICATION -I"$src" -I"$here" -I"$here/../../tl06/display/rotate")
gl=(-l:libEGL.so.1 -l:libGLESv2.so.2 -ldl)
link=()
direct=()
if [[ $# == 3 ]]; then
    iris=$(realpath -e "$3")
    # A host GLVND or another Mesa cannot provide this Gallium's GL context.
    tree=$(realpath -e "$(dirname "$iris")/../../..")
    egl=$(realpath -e "$tree/egl/libEGL.so.1")
    gles=$(realpath -e "$tree/mesa/glapi/es2api/libGLESv2.so.2")
    gbm=$(realpath -e "$tree/gbm/libgbm.so.1")
    for frontend in "$egl" "$gles"; do
        readelf -d "$frontend" > "$out/$(basename "$frontend").dynamic"
        grep -F 'Shared library: [libgallium-26.2.7.so]' "$out/$(basename "$frontend").dynamic"
    done
    nm -D --defined-only "$iris" > "$out/iris-exports"
    grep -E ' T n150_iris_check3_v1(@.*)?$' "$out/iris-exports"
    direct=(-DCHECK3_LINK_IRIS)
    link=("${direct[@]}" "$iris" "-Wl,-rpath,$(dirname "$iris")")
    gl=("$egl" "$gles" "-Wl,-rpath,$(dirname "$egl"):$(dirname "$gles")" -ldl)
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
"${cc[@]}" "${direct[@]}" "$here/no_context.c" "$out/qualification.so" -o "$out/no-context"
if [[ $# == 3 ]]; then
    # SONAMEs alone do not prove which files the dynamic loader selected.
    LD_TRACE_LOADED_OBJECTS=1 "$out/no-context" > "$out/loaded"
    check_loaded() {
        local file
        file=$(awk -v name="$1" '$1 == name && $2 == "=>" {print $3}' "$out/loaded")
        [[ -n $file && $(realpath -e "$file") == "$2" ]]
    }
    check_loaded libgallium-26.2.7.so "$iris"
    check_loaded libEGL.so.1 "$egl"
    check_loaded libGLESv2.so.2 "$gles"
    check_loaded libgbm.so.1 "$gbm"
fi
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
