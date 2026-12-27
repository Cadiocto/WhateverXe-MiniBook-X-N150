#!/bin/bash
set -euo pipefail
src=$(realpath "$1")
out=$(realpath -m "$2")
here=$(dirname "$(realpath "$0")")
mkdir "$out"
cd "$src"
# Reuse the stock no-window context creation, change only expected outcome.
sed -e 's/^#include "first.c"/#include "first.h"\nextern void check_drift(int,const struct first_result *);/' \
    -e '/^    assert(r.sent/,/^    struct first_result repeat.*;/c\    check_drift(rc,\&r);\n    struct first_result repeat = {0};' software.c > "$out/main.c"
gcc -std=gnu11 -O2 -Wall -Wextra -Werror -DCHECK3_SOFTWARE "${@:3}" -I. \
    -I"$here/../../tl06/display/rotate" "$out/main.c" first.c "$here/binding.c" \
    -Wl,--wrap=glBindBufferRange,--wrap=glDispatchCompute,--wrap=glMapBufferRange,--wrap=glClientWaitSync \
    -l:libEGL.so.1 -l:libGLESv2.so.2 -o "$out/check"
for test in WIDE COPY; do
    env -i PATH="$PATH" EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
        MESA_SHADER_CACHE_DISABLE=true LP_NUM_THREADS=2 "$test=1" timeout 90s stdbuf -oL "$out/check"
done
