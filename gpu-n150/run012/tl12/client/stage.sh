#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run only on the Linux build host. Assemble the actual capture client once.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "$here/../..")
src=$(realpath -m "$1")
mkdir "$src"
mkdir -p "$src"/{tl11/{first,recovery/preflight},tl12/stop}
a="$src/tl11/first"
b="$root/tl11/first"
cp "$root/tl10/first/"{first.c,first.h,policy.h,software.c,checks.c} "$a/"
for p in first capture; do
    patch --batch --fuzz=0 -p1 -d "$a" < "$b/$p.diff"
done
rm "$a/software.c" "$a/checks.c"
cp "$b"/{check3_abi.h,providers.c,capture.inc,capture.h,no_context.c,check3_session.h,capture_test.inc,test_capture.py} "$a/"
cp "$root/tl11/recovery/preflight/check3_result.py" "$src/tl11/recovery/preflight/"
cp "$here/../stop/"{client,receive,receipt}.h "$src/tl12/stop/"
cp "$here/../stop/matrix.c" "$src/tl12/stop/"
cp "$here"/{abi.c,build.sh,review.py} "$src/"
# OI ioctl uses a signed int command. Only change the fixture's interceptor.
python3 -IB - "$b/transport_test.c" "$a/transport_test.c" <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
prototype="int __wrap_ioctl(int descriptor, unsigned long command, ...)"
if s.count(prototype)!=1:
    raise SystemExit('unexpected ioctl fixture prototype')
Path(sys.argv[2]).write_text(s.replace(prototype,
    '#if defined(__sun)\n'+prototype.replace('unsigned long','int')+
    '\n#else\n'+prototype+'\n#endif'))
PY
# hostgl.h is a Linux-only declaration set, never staged for OpenIndiana.
(cd "$src"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$src.sha256"
