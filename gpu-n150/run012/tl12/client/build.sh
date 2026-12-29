#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run in a new, private scratch tree. Production capture never uses a wrapper.
set -euo pipefail
export LC_ALL=C
umask 077
cd "$(dirname "$0")"
out=$1
mkdir "$out"
sha256sum -c "$2" > "$out/inputs.log"
cp "$2" "$out/inputs.sha256"
a=tl11/first
cc=(-m64 -std=gnu11 -O2 -Wall -Wextra -Werror -DCHECK3_QUALIFICATION -DCHECK3_CAPTURE
    -I"$a" -Itl12/stop)
src=("$a/first.c" "$a/providers.c")
if [[ ${3:-} == linux-control ]]; then
    [[ $(uname -sm) == 'Linux x86_64' && -f $4/hostgl.h ]]
    cc=(gcc "${cc[@]}" -I"$4")
    linker=(/usr/bin/ld -shared -z noexecstack)
    gl=(-l:libEGL.so.1 -l:libGLESv2.so.2 -ldl)
    ldd=(ldd -r)
else
    [[ $# == 2 && $(uname -s) == SunOS && $(isainfo -k) == amd64 ]]
    cc=(/usr/gcc/14/bin/gcc "${cc[@]}" -D__EXTENSIONS__ -DEGL_NO_X11 -include sys/ioccom.h)
    mesa=/usr/lib/mesa/amd64
    linker=(/usr/bin/ld -64 -G -B direct)
    gl=(-L"$mesa" -lEGL -lGLESv2 -ldl)
    export LD_LIBRARY_PATH_64="$mesa"
    ldd=(/usr/bin/ldd -r)
    pkg list -Hv x11/library/mesa > "$out/mesa.txt"
    sha256sum /usr/include/{EGL/egl.h,GLES3/gl31.h} "$mesa"/{libEGL.so.1,libGLESv2.so.2} > "$out/mesa.sha256"
fi
{ uname -sm; "${cc[0]}" -dumpfullversion; } > "$out/platform.txt"
set -x
"${cc[@]}" abi.c -o abi
./abi > "$out/abi.txt"
so=qualification-capture.so
# GCC 14 on OI adds its own library directory to both dynamic search
# paths when driving the link. This C-only DSO needs neither that path
# nor the GCC CRT. Keep normal driver links for the test executables.
"${cc[@]}" -fPIC -c "${src[0]}" -o first.o
"${cc[@]}" -fPIC -c "${src[1]}" -o providers.o
"${linker[@]}" -z defs -z text -z now -o "$so" first.o providers.o "${gl[@]}" -lc
readelf -W -h -d --dyn-syms "$so" > "$out/elf.txt"
"${ldd[@]}" "./$so" > "$out/ldd.txt" 2>&1
"${cc[@]}" "$a/no_context.c" "./$so" "${gl[@]}" -o deny
./deny > "$out/deny.txt"
# Compile a completely separate binary. Redirect ioctl at compile time only
# in this fixture, including its libc prototype. No fixture files leave /var/tmp.
"${cc[@]}" -DCHECK3_FIXTURE -DCHECK3_LINK_IRIS -Dioctl=__wrap_ioctl \
    "${src[@]}" "$a/transport_test.c" "${gl[@]}" -o fixture
python3 -IB "$a/test_capture.py" ./fixture > "$out/synthetic.txt"
./fixture bad-node >> "$out/synthetic.txt"
./fixture fork-node >> "$out/synthetic.txt"
"${cc[@]}" -D_REENTRANT tl12/stop/matrix.c -lpthread -o matrix
./matrix > "$out/stop.txt"
cp "$so" "$out/$so"
sha256sum "$so" > "$out/elf.sha256"
python3 -IB review.py "$out" "${3:-native}"
