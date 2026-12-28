#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux, isolated RAM supplier plus a real two-process byte stream.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$d"
bash ../../tl12/client/stage.sh "$t/src" >/dev/null
a="$t/src/tl11/first"
p=../../tl12/stop
for name in receipt snapshot; do
    sed -n "/^+lkpi_npe_${name}_v1(/,/^+}/p" "$p/route.diff" | sed 's/^+//' > "$t/$name.inc"
    test "$(grep -c "^lkpi_npe_${name}_v1(" "$t/$name.inc")" = 1
done
# Same BEGIN/BIND/JOB/RETIRED/END and simulated ioctl as TL11.
sed -e '/^static struct n150_channel channel;/,/^}/d' -e '/^int main(/,$d' "$a/transport_test.c" > "$t/fixture.inc"
gcc -O1 -Werror -Wall -Wextra -std=gnu11 -I"$t" -I"$a" -I"$p"     -DCHECK3_QUALIFICATION -DCHECK3_LINK_IRIS -DCHECK3_FIXTURE -Dioctl=__wrap_ioctl     -fno-omit-frame-pointer -fsanitize=address,undefined -no-pie     "$a/providers.c" channel.c -o "$t/channel"
for sample in good timeout disconnect idle drain missing reopen wrong fork deadline     stale job early_eof short extra reserved status retry_data no_eof cancel; do
    timeout 6s "$t/channel" "$sample"
done
