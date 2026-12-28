#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# CPU-only on Linux. No direct rendering device, install, deployment or recording.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
test ! -e /dev/dri && test ! -L /dev/dri || exit 77
here=$(dirname "$(realpath "$0")")
v=$(realpath "$here/../../tl11")
mesa=$(realpath -e "$1")
pair=$(realpath -e "$2")
work=$(realpath -m "$3")
test "$(git -C "$mesa" rev-parse HEAD)" = b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae
test "$(git -C "$mesa" rev-parse HEAD^{tree})" = 5d72cf386d359199ed991d1da2930d82620e30e8
mkdir "$work"
unset DISPLAY WAYLAND_DISPLAY
export PATH="/usr/lib/llvm-19/bin:$PATH"
export MESA_SHADER_CACHE_DISABLE=true
bash "$v/first/check.sh" "$work/control" "$pair"
bash "$v/first/mesa.sh" "$mesa" "$work/control" "$work/private" full
bash "$v/first/noop/check.sh" "$work/private" "$work/control" "$pair" "$work/replay"
sha256sum "$work/replay/observed.bin"
python3 -IB "$here/test_inventory.py"
python3 -IB "$here/inventory.py" "$work/replay/observed.bin"
echo "Private Mesa and noop replay completed. No GPU execution."
