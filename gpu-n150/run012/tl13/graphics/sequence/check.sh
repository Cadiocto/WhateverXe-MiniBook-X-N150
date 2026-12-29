#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Usage: bash check.sh MESA_SOURCE NEW_DIRECTORY [RUN012]
set -euo pipefail
[[ ( $# == 2 || $# == 3 ) && $(uname -sm) == 'Linux x86_64' ]]
export LC_ALL=C LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export EGL_PLATFORM=surfaceless MESA_SHADER_CACHE_DISABLE=true
unset WAYLAND_DISPLAY DISPLAY MESA_LOADER_DRIVER_OVERRIDE DRI_PRIME INTEL_NO_HW N150_SEQUENCE_FAULT
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
here=$(dirname "$(realpath "$0")")
root=$(realpath -e "${3:-$here/../../..}")
headers=$(realpath -e "$1")
[[ -f $headers/GLES3/gl31.h ]] || headers="$headers/include"
[[ -f $headers/GLES3/gl31.h && -f $headers/EGL/eglext.h ]]
out=$(realpath -m "$2")
mkdir "$out"
cd "$out"
cp "$root"/tl10/first/{checks.c,first.c,first.h,policy.h,software.c} .
patch --batch --fuzz=0 -s -p1 < "$root/tl11/first/first.diff"
sha256sum --quiet -c - <<'SUM'
3319b8fea1eac633bffaeaa36f27054b4c82a24be3ffe25ea01fb006a2c0093b  first.c
fa64970197a1cc8321e99ebfa9ab324b054c6729f9b21fd1ce692c3c277e6fa9  first.h
f8a7cc21e9bf4f755e6df1fd5d8264124a32e9e1b1290170e1ef1d83583050b2  policy.h
SUM
{
    echo 'static bool'
    sed -n '/^bound(void /,/^}/p' first.c
    sed -n '/^    static const char \*src =$/,/^        .*";$/p' first.c
} > tl11.inc
gcc -std=gnu11 -O2 -Wall -Wextra -Werror -fno-omit-frame-pointer -fsanitize=address,undefined \
    -no-pie -fno-sanitize-recover=all -DCHECK3_SOFTWARE -I"$headers" -I. "$here/sequence.c" \
    -Wl,-z,now,-z,defs,--wrap=glClientWaitSync -l:libEGL.so.1 -l:libGLESv2.so.2 -o sequence
timeout 30s ./sequence | tee result.log
for fault in render compute binding stale timeout renderer environment; do
    mkdir "$fault"
    (
        cd "$fault"
        rc=0
        if [[ $fault == environment ]]; then
            env -u LIBGL_ALWAYS_SOFTWARE timeout 20s ../sequence > log 2>&1 || rc=$?
            [[ $rc == 2 ]]
        else
            N150_SEQUENCE_FAULT="$fault" timeout 20s ../sequence > log 2>&1 || rc=$?
            [[ $rc == 1 ]]
            case $fault in
                binding) key='bound(d,ctx,compute,buf[0])' ;;
                timeout) key='state==GL_CONDITION_SATISFIED || state==GL_ALREADY_SIGNALED' ;;
                renderer) key='software(renderer) && glGetError()==GL_NO_ERROR' ;;
                render) key='before[i]==seed_word(&id,i)' ;;
                *) key='!mismatches(&id,after)' ;;
            esac
            grep -qF "failed: $key" log
        fi
        [[ ! -e sequence.bin ]]
        echo "Rejected $fault control"
    )
done
python3 -IB "$here/replay.py" sequence.bin | tee replay.log
sha256sum sequence.bin > sequence.sha256
sha256sum --quiet -c sequence.sha256
