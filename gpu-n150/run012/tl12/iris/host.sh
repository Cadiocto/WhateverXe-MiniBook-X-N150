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
for variant in A0 A1; do python3 -IB "$here/../../tl13/iris/tree.py" "$pair/$variant"; done
export PATH="/usr/lib/llvm-19/bin:$PATH"
export MESA_SHADER_CACHE_DISABLE=true
bash "$here/../../tl13/iris/manager.sh" "$mesa"
bash "$v/first/check.sh" "$work/control" "$pair"
bash "$v/first/mesa.sh" "$mesa" "$work/control" "$work/private" full
bash "$here/../../tl13/iris/witness.sh" "$work/private"
bash "$v/first/noop/check.sh" "$work/private" "$work/control" "$pair" "$work/replay"
sha256sum "$work/replay/observed.bin"
python3 -IB "$here/test_inventory.py"
python3 -IB "$here/inventory.py" "$work/replay/observed.bin"
echo "Private Mesa and noop replay completed. No GPU execution."
# The baseline above is immutable evidence. Instrument a private temporary
# source after collecting it and require an identical second no-op record.
backend="$work/private/mesa/src/gallium/drivers/iris/i915/iris_kmd_backend.c"
python3 -IB "$here/roles.py" "$backend" > "$work/annotated.c"
cp "$work/annotated.c" "$backend"
# Instrument only the disposable second build. Keep the two NOOP calls separate.
aux="$here/../../tl13/lead-cross/review/test/mesa-aux.diff"
git -C "$work/private/mesa" apply --check "$aux"
git -C "$work/private/mesa" apply "$aux"
git -C "$work/private/mesa" apply --reverse --check "$aux"
sha256sum "$aux"
echo TL13_ROLES_BEGIN
ninja -C "$work/private/build" -j"${JOBS:-2}" src/gallium/targets/dri/libgallium-26.2.7.so
N150_SHIM_STATE="$work/readonly.bin" INTEL_DEBUG=cs bash "$v/first/noop/check.sh" "$work/private" "$work/control" "$pair" "$work/roles" 2>&1 | tee "$work/writers.log"
echo TL13_ROLES_END
python3 -IB "$here/../../tl13/iris/auxiliary.py" "$work/roles/observed.bin" "$work/writers.log"
cmp "$work/replay/observed.bin" "$work/roles/observed.bin"
test "$(grep -c '^CPU writer .* role=target$' "$work/writers.log")" = 2
test "$(grep -c '^CPU writer .* role=fine-fence$' "$work/writers.log")" = 2
test "$(grep -c '^CPU writer .* role=workaround$' "$work/writers.log")" = 2
echo "CPU replay byte match. All three writers identified. No GPU execution."
# Synthetic record with zeroed userspace pointers.
printf 'TL13_RECORD %s\n' "$(base64 -w0 "$work/replay/observed.bin")"
python3 -IB "$here/../../tl13/iris/indirect.py" "$work/roles/observed.bin" "$work/writers.log" "$work/readonly.bin"
rm "$work/readonly.bin"
# Upstream Iris is a separate build, without any CHECK-3 changes.
bash "$here/../../tl13/iris/sequence/check.sh" "$mesa" "$work/control" "$work/upstream"
