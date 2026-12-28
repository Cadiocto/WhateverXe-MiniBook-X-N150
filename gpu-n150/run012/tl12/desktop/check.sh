#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux amd64 only. No installation or access to a physical display.
# Arguments: TL11_VIEW XCB_INCLUDE MESA MARCO MEDIA_HEADERS NEW_OUTPUT
set -euo pipefail
[[ $# == 6 && $(uname -sm) == 'Linux x86_64' ]]
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe MESA_SHADER_CACHE_DISABLE=true
unset DISPLAY WAYLAND_DISPLAY DRI_PRIME INTEL_NO_HW MESA_LOADER_DRIVER_OVERRIDE
here=$(dirname "$(realpath "$0")")
v=$(realpath "$here/../../tl11")
view=$(realpath -e "$1")
x=$(realpath -e "$2")
mesa=$(realpath -e "$3")
marco=$(realpath -e "$4")
h=$(realpath -e "$5")
out=$(realpath -m "$6")
mkdir "$out"
export TMPDIR="$out"
cd "$out"
check_source() {
    local src=$1 pin=$2 tree=$3
    [[ $(git -C "$src" rev-parse HEAD) == "$pin" ]]
    [[ $(git -C "$src" rev-parse 'HEAD^{tree}') == "$tree" ]]
    git -C "$src" diff --no-ext-diff --exit-code HEAD --
}
check_source "$mesa" b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae 5d72cf386d359199ed991d1da2930d82620e30e8
check_source "$marco" 59275bd6d149c0c186346fea7ef83d6de61281c4 2e6f664b2e978e71003cecaa39bffffcf9970992
check_source "$h/ffmpeg" bfc1195a2bc9b3d88cd4d1fddfb23193a6ef08ee 1b7a172a670a09e280ab1e5f34b2c79ad02386c9
check_source "$h/va" 217da1c28336d6a7e9c0c4cb8f1c303968a675f1 00a6f7bdb46ebcb8fdeb4add89782bb6faea821d
check_source "$h/libdrm" aa85ef05e1c3f8a79ef269761119bdc22e52e167 3d40d3a3a98942df2146141a9474bfb6dd5bbde5
# Each patch is exercised and reversed in a disposable tree.
check_patch() (
    local src=$1 patch=$2 target=$3
    mkdir "$target"
    cd "$target"
    mapfile -t files < <(sed -n 's,^--- a/,,p' "$patch")
    [[ ${#files[@]} -gt 0 ]]
    git -C "$src" archive HEAD -- "${files[@]}" | tar -xf -
    git init -q
    git add -f .
    before=$(git write-tree)
    git apply --index --whitespace=error-all "$patch"
    echo "$target $before $(git write-tree)"
    git apply --index --whitespace=error-all -R "$patch"
    [[ $(git write-tree) == "$before" ]]
)
check_patch "$mesa" "$v/first/mesa-26.2.7.diff" iris
check_patch "$marco" "$v/marco/idle.diff" marco

# Syntax, link and imports only. Never run the VM-only GLX/XTEST client.
cc=(gcc -std=gnu11 -O2 -Wall -Wextra -Werror -I"$x" -Wl,-z,now,-z,defs)
"${cc[@]}" "$v/../../run010/client10.c" -l:libX11.so.6 -l:libXtst.so.6 -l:libGL.so.1 -o glx
nm -D glx | awk '$1=="U" && $2~/^glX/{print $2}' | sort > glx.txt
diff -u <(printf '%s\n' glXChooseVisual glXCreateContext glXDestroyContext glXIsDirect \
    glXMakeCurrent glXQueryServerString glXQueryVersion glXSwapBuffers glXWaitGL) glx.txt
echo 'GLX client: 9 imports, link only.'
# Marco queue rules using protocol constants and synthetic event fields.
# These mock field types do not provide libXpresent ABI coverage.
mkdir -p event/X11/extensions
cat > event/X11/extensions/Xpresent.h <<'HEADER'
#include <X11/extensions/presenttokens.h>
typedef struct {
    XID eid;
    Window window;
    int send_event;
    uint32_t serial_number;
    uint8_t kind, mode;
} XPresentCompleteNotifyEvent;
typedef struct {
    XID eid;
    Window window;
    int send_event;
    uint32_t serial_number;
    Pixmap pixmap;
    XID idle_fence;
} XPresentIdleNotifyEvent;
HEADER
{
    echo '#include "n150-present.h"'
    echo '#include <assert.h>'
    echo '#include <stdio.h>'
    sed -n '/^static void skip_after_flip(/,/^}/p; /^static void reorder(/,/^}/p' "$v/marco/present.c"
    echo 'int main(void) { reorder(); skip_after_flip(0); skip_after_flip(1); }'
} > event.c
"${cc[@]}" -Ievent -I"$v/marco" event.c -o events
./events
echo 'Marco queue: flip, three skips, early and late idle. Event fixture only.'
(cd "$v/../../run010" && python3 -B -m unittest -v test_session10 test_mesa10 test_timing10 test_planes10)
(cd "$v/../../run011" && python3 -B -m unittest -v test_ddx11 test_integration test_input11 \
    test_stream test_client test_clock test_desk_trial11)

bash "$v/desktop/check.sh" "$view" "$out/desktop"
d="$out/desktop/tl11/gpu-n150/run012/tl06/composition"
(cd "$d" && sha256sum -c "$here/composition.sha256")
"${cc[@]}" -I"$d" -I"$mesa/include" -I"$mesa/src/gbm/main" \
    -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie \
    "$here/dri3.c" "$d/x11.c" -l:libxcb.so.1 -l:libxcb-present.so.0 -l:libxcb-dri3.so.0 -o dri3
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 timeout 15s ./dri3
bash "$v/render/check.sh" "$out/desktop/tl11" "$mesa" "$x" "$out/render"
bash "$v/desktop2/check.sh" "$out/desktop/tl11" "$mesa" "$x" "$out/canvas" "$v/render"
bash "$v/media/check.sh" "$out/desktop" "$out/media" "$h" "$mesa" "$x"
bash "$v/media/check-avsync.sh" "$out/avsync" "$out/media/avsync"
echo 'TL12 desktop CPU regressions complete. No hardware qualification.'
