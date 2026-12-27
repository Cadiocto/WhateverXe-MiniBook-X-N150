#!/usr/bin/env bash
# Linux x86-64 CPU only. Usage: bash check.sh NEW_OUTPUT
set -euo pipefail
export LC_ALL=C
out=$(realpath -m "${1:?new output directory}")
mkdir "$out"
cd "$(dirname "$0")"
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O2 -I../../tl06/display/rotate)
gl=(-l:libEGL.so.1 -l:libGLESv2.so.2)
sha256sum first.c first.h policy.h software.c checks.c ../../tl06/first/guarded.c
"${cc[@]}" -c first.c -o "$out/default.o"
test -z "$(nm -u "$out/default.o")"
"${cc[@]}" checks.c "$out/default.o" -o "$out/policy" -fsanitize=undefined -fno-sanitize-recover=all
"$out/policy"
"${cc[@]}" -DCHECK3_QUALIFICATION -c first.c -o "$out/client.o"
nm -u "$out/client.o" > "$out/required.txt"
for sym in first_npe_begin first_iris_bind first_iris_submission first_rcs_retired first_npe_end; do
    grep " U $sym$" "$out/required.txt"
done
for test in DENY MALFORMED; do
    "${cc[@]}" -DCHECK3_QUALIFICATION "-D$test" checks.c "$out/client.o" "${gl[@]}" -o "$out/reject"
    "$out/reject"
done
run() {
    local profile=$1
    shift
    "${cc[@]}" -DCHECK3_SOFTWARE "$@" software.c "${gl[@]}" -o "$out/$profile"
    env -i PATH="$PATH" EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
        MESA_SHADER_CACHE_DISABLE=true LP_NUM_THREADS=2 timeout 10s "$out/$profile"
}
run before -DSTALE_FIXTURE -DBASELINE
run after -DSTALE_FIXTURE
run deadline -DDEADLINE_FIXTURE
run control
echo "Only the software control ran. CHECK-3 hardware HOLD."
