#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run only in a clean, pre-provisioned disposable OpenIndiana amd64 build VM.
# No package install, loader probe, system path modification or device access.
set -euo pipefail
[[ $# == 3 && $(uname -s) == SunOS && $(isainfo -k) == amd64 ]]
export LC_ALL=C PATH=/usr/gcc/14/bin:/usr/bin:/usr/sbin
export PKG_CONFIG_PATH=/usr/lib/amd64/pkgconfig:/usr/lib/pkgconfig
export CC=/usr/gcc/14/bin/gcc CFLAGS=-m64 LDFLAGS=-m64
here=$(dirname "$(realpath "$0")")
mkdir "$3"
out=$(realpath "$3")
python3 -IB "$here/verify.py" stage "$1" "$2" "$out/ddx"
pkg list -Hv x11/server/xorg > "$out/xorg-package.txt"
grep -Eq '^pkg://openindiana\.org/x11/server/xorg@1\.19\.7(,5\.11)?-2026\.0\.0\.18:[0-9TZ]+[[:space:]]' "$out/xorg-package.txt"
pkg-config --exists xorg-server xproto fontsproto pixman-1
[[ $(pkg-config --modversion xorg-server) == 1.19.7 ]]
"$CC" --version > "$out/gcc.txt"
pkg-config --cflags xorg-server > "$out/cflags.txt"
read -r -a flags < "$out/cflags.txt"
# Preserve generated macro values even if the stricter release check fails.
"$CC" -std=gnu11 -m64 "${flags[@]}" -dM -E "$here/probe.c" > "$out/header-macros.txt"
"$CC" -std=gnu11 -m64 "${flags[@]}" "$here/probe.c" -o "$out/probe"
"$out/probe" | tee "$out/abi.txt"
(
    cd "$out/ddx"
    NOCONFIGURE=1 /usr/bin/bash ./autogen.sh
    ac_cv_prog_cc_c23=no ./configure --disable-static
    gmake -C src illumosfb_drv.la V=1
) > "$out/build.log" 2>&1
module="$out/ddx/src/.libs/illumosfb_drv.so"
test -s "$module"
elfdump -e "$module" > "$out/header.txt"
elfdump -s -N .dynsym "$module" > "$out/symbols.txt"
grep -Eq 'ei_class:[[:space:]]+ELFCLASS64([[:space:]]|$)' "$out/header.txt"
grep -Eq 'ei_osabi:[[:space:]]+ELFOSABI_SOLARIS([[:space:]]|$)' "$out/header.txt"
grep -Eq 'e_machine:[[:space:]]+EM_AMD64([[:space:]]|$)' "$out/header.txt"
grep -Eq '[[:space:]]illumosfbModuleData$' "$out/symbols.txt"
digest -a sha256 "$module" > "$out/sha256.txt"
echo 'VM build and SDK probe complete. No DDX loaded.'
# Keep a differing build for analysis. Exact #12 identity remains mandatory for stock.
python3 -IB "$here/verify.py" stock "$module"
