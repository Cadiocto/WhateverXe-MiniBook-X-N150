#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux amd64 compile-time comparison of two preprocessed vgatext units.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
[[ $# == 5 && $(uname -sm) == 'Linux x86_64' ]]
gate=$(realpath -e "$1")
sqlite=$(realpath -e "$2")
before=$(realpath -e "$3/private.i")
after=$(realpath -e "$4/private.i")
out=$(realpath -m "$5")
[[ "$out" != *[[:space:]]* ]]
mkdir "$out"
cd "$out"
g=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
s=f3d536d37825302e31ed0eddd811c689f38f85a3
git -C "$gate" archive "$g" usr/src/tools/smatch/src | tar -xf -
mkdir sqlite
git -C "$sqlite" archive "$s" | tar -C sqlite -xf -
(
    cd sqlite
    gcc -O2 tool/mksourceid.c -o mksourceid
    tclsh tool/mksqlite3h.tcl . > ../sqlite3.h
)
# The Linux host uses libcrypto for the tool's illumos libmd interface.
# The kernel inputs, Smatch sources and checks are not edited.
cat > md5.h <<'EOF'
#include <openssl/md5.h>
#define md5_calc(out, src, size) ((void)MD5((const unsigned char *)(src), (size), (out)))
EOF
dir=usr/src/tools/smatch/src
make -C "$dir" -j"${JOBS:-3}" smatch \
    CFLAGS="-O1 -std=gnu11 -I$PWD -Wno-deprecated-declarations" \
    SMATCH_LDFLAGS="-l:libsqlite3.so.0 -lcrypto -lm" > build.log 2>&1
cp "$before" before.c
cp "$after" after.c
check() {
    "$dir/smatch" --project=illumos_kernel --fatal-checks -m64 \
        -D__illumos__ -D__sun -D_KERNEL "$1.c" > "$1.log" 2>&1
}
rc=0
check before || rc=$?
[[ $rc == 1 && $(wc -l < before.log) == 5 ]]
[[ $(grep -c "unknown type for func '__atomic_load_n'" before.log) == 2 ]]
[[ $(grep -c "unknown type for func '__atomic_store_n'" before.log) == 3 ]]
check after
[[ ! -s after.log ]]
printf '%s\n' "Gate $g, SQLite header $s" "Linux host, --project=illumos_kernel --fatal-checks"
sha256sum before.c after.c
cat before.log
echo '5 prior errors reproduced, 0 current diagnostics. Static compilation only.'
