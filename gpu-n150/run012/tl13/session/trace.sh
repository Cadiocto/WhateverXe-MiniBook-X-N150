#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
here=$(dirname "$(realpath "$0")")
out=$(realpath -m "${1:?new directory}")
mkdir "$out"
mkdir -p "$out"/{tl12/desktop,tl13/media}
cp "$here"/../../tl12/desktop/frames.py "$out/tl12/desktop"
cd "$out/tl13/media"
cp "$here"/../media/{metrics.py,timeline.h,timeline.inc,trace-test.c,after.sha256} .
cc=(gcc -O2 -Werror -Wall -Wextra -std=gnu11 -I. -fno-omit-frame-pointer
    -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie "$here/trace.c")
"${cc[@]}" -DPRIOR -o prior
./prior silent >before.csv
./prior av >prior-av.csv
git apply --no-index --whitespace=error-all "$here/media.diff"
git apply --no-index --check -R "$here/media.diff"
"${cc[@]}" -DBEFORE_ORDER -o before-order
./before-order faults
git apply --no-index --unidiff-zero --whitespace=error-all "$here/account.diff"
git apply --no-index --unidiff-zero --check -R "$here/account.diff"
grep '  timeline\.' after.sha256 | sha256sum --quiet -c -
"${cc[@]}" -DBEFORE_TIMES -o before-times
./before-times bounds
git apply --no-index --whitespace=error-all "$here/bounds.diff"
git apply --no-index --check -R "$here/bounds.diff"
git apply --no-index --whitespace=error-all -p3 --exclude=decode.c "$here/drop-peak.diff"
git apply --no-index --check -R -p3 --exclude=decode.c "$here/drop-peak.diff"
cp "$here/account.py" .
grep '  timeline\.' after.sha256 | sha256sum --quiet -c -
"${cc[@]}" -o fixed
./fixed faults
./fixed account >account.csv
./fixed silent >silent.csv
./fixed av >av.csv
cmp prior-av.csv av.csv
python3 -IB metrics.py av.csv --test
python3 -IB "$here/test_trace.py"
python3 -IB "$here/test_account.py"
