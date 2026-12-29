#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Paired vgatext code. Linux tests use a RAM file table, panel and DDI queue.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
cd "$(dirname "$(realpath "$0")")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
p=../../tl12
sed -n '/^+lkpi_npe_receipt_v1(/,/^+}/p' "$p/stop/route.diff" | sed 's/^+//' > "$tmp/route.inc"
sed -n '/^+struct drm_file;/,/^+#endif/p' "$p/owner/owner.diff" | sed 's/^+//' > "$tmp/prior.inc"
# Match the pinned offset in the post-BAR4 console source and verify both slices.
echo "9366a5eca475dadf21ffb0c0adc117d6b797846de1ade494a9080ba55165407b  $tmp/prior.inc" | sha256sum --quiet -c -
awk 'BEGIN {for (i=0;i<879;i++) print ""} {print}' "$tmp/prior.inc" > "$tmp/source"
patch --batch --fuzz=0 -s -o "$tmp/after" "$tmp/source" <session.diff
sed -n '/^struct drm_file;/,$p' "$tmp/after" > "$tmp/session.inc"
echo "3427f6b26a43219288f7d6fd3a1852eef100b2c5d10198ae9e63b8099dc8cd5a  $tmp/session.inc" | sha256sum --quiet -c -
mv "$tmp/session.inc" "$tmp/rejected.inc"
patch --batch --fuzz=0 -s -o "$tmp/fixed" "$tmp/after" <preopen.diff
sed -n '/^struct drm_file;/,$p' "$tmp/fixed" > "$tmp/session.inc"
echo "d2adca7cfba42e39ed17d4f0b4c986cea53f2e94a2d3b7ec65420648f56596d7  $tmp/session.inc" | sha256sum --quiet -c -
patch --batch --fuzz=0 -s -o "$tmp/rechecked" "$tmp/fixed" <valid.diff
sed -n '/^struct drm_file;/,$p' "$tmp/rechecked" > "$tmp/session.inc"
echo "2c4aadc1df2e3a01cc01b019cf08d493e6d7fc982f0defd6d240cd28f7987f23  $tmp/session.inc" | sha256sum --quiet -c -
for variant in prior rejected session; do
    sed '/^#endif$/d' "$tmp/$variant.inc" > "$tmp/owner.inc"
    grep -qx 'vgatext_npe_service(uint_t command, const void \*opening, const void \*process,' "$tmp/owner.inc"
    # Retain the same DDI transfer and shutdown fixtures for both versions.
    sed -e '/^static void \*worker(/,$d' \
        -e '/typedef struct { int unused; } npe_panel_t;/c\#include "session-fixture.h"' \
        -e '/unsigned npe_busy;/a\    dev_info_t *devi;' \
        -e 's/\&stage, \&panel, VGT_FROZEN/\&stage, NULL, 0, \&dev/' \
        -e '/^    \*s = \&stage;/a\    sc.npe_busy=VGT_FROZEN; sc.npe_panel=p;' watch.c > "$tmp/test.c"
    defines=(-D"TEST_$variant")
    if [[ $variant != prior ]]; then
        if [[ $variant == rejected ]]; then defines+=(-DTEST_session); fi
        sed -n '/^static pthread_barrier_t race;/,/^#endif$/{ /^#endif$/!p; }' watch.c >> "$tmp/test.c"
    fi
    echo '#include "session-test.inc"' >> "$tmp/test.c"
    gcc -O1 -Werror -Wall -Wextra -pthread -std=gnu11 -I. -I"$tmp" -I"$p/stop" -I../../tl11/first \
        -fno-optimize-sibling-calls -fno-omit-frame-pointer -fsanitize=address,undefined \
        "${defines[@]}" -no-pie "$tmp/test.c" -o "$tmp/check"
    timeout 15s "$tmp/check"
done
