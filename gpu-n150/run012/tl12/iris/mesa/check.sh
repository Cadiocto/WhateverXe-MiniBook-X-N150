#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Partial, Linux CPU-only check. No real contexts, LD_PRELOAD or device nodes.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' ]]
here=$(dirname "$(realpath "$0")")
export f=$(realpath "$here/../../../tl11/first")
repo=$(realpath "$1")
control=$(realpath "$2")
export control
out=$(realpath -m "$3")
pin=b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae
mkdir "$out"
mkdir "$out/raw"
git clone -q --no-hardlinks --no-checkout -- "$repo" "$out/raw/mesa"
cd "$out/raw/mesa"
git checkout -q --detach "$pin"
[[ $(git rev-parse HEAD) == "$pin" ]]
git apply --index --whitespace=error-all "$f/mesa-26.2.7.diff"
git apply --index --reverse --check "$f/mesa-26.2.7.diff"
tree=$(git write-tree)
[[ $tree == 218811fee8fcf9611381ce291ef1d504e404f42d ]]
echo "pinned=$pin patched=$tree"
src="$control/tl11/first"
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -DCHECK3_QUALIFICATION -DCHECK3_SDK \
    -Iinclude -c "$src/first.c" -o "$out/sdk.o"
cmp "$control/strict.o" "$out/sdk.o"
sha256sum "$out/sdk.o" "$f/mesa-26.2.7.diff"
cd "$out"
export a=$out
meson setup core raw/mesa -Dgallium-drivers= -Dvulkan-drivers= -Dplatforms= -Dglx=disabled -Dgbm=disabled -Degl=disabled -Dglvnd=disabled -Dopengl=false -Dgles1=disabled -Dgles2=disabled -Dllvm=disabled -Dtools=drm-shim -Dvideo-codecs= -Dgallium-va=disabled -Dbuildtype=plain -Db_ndebug=true -Dintel-elk=false --wrap-mode=nodownload
cat >libnames <<'EOF'
src/c11/impl/libmesa_util_c11.a
src/util/blake3/libblake3.a
src/util/libmesa_util_clflush.a
src/util/libmesa_util_clflushopt.a
src/util/libmesa_util_simd.a
src/util/libmesa_util.a
src/util/libxmlconfig.a
src/util/libparson.a
src/drm-shim/libdrm_shim.a
EOF
mapfile -t libs <libnames
ninja -C core -j"${JOBS:-2}" "${libs[@]}"
(
o=$a/trial/src
mkdir -p "$o"/{util/format,intel/dev,compiler/nir,mesa}
cd "$a/raw/mesa/src"
python3 util/format/u_format_table.py util/format/u_format.yaml --enums > "$o/util/format/u_format_gen.h"
python3 intel/dev/gen_wa_helpers.py intel/dev/mesa_defs.json "$o/intel/dev/intel_wa.h" "$o/intel/dev/intel_wa.c"
python3 intel/dev/intel_device_info_gen_h.py "$o/intel/dev/intel_device_info_gen.h"
python3 compiler/builtin_types_h.py "$o/compiler/builtin_types.h"
python3 compiler/nir/nir_opcodes_h.py > "$o/compiler/nir/nir_opcodes.h"
python3 compiler/nir/nir_intrinsics_h.py --out "$o/compiler/nir/nir_intrinsics.h"
python3 compiler/nir/nir_intrinsics_indices_h.py --out "$o/compiler/nir/nir_intrinsics_indices.h"
python3 compiler/nir/nir_builder_opcodes_h.py > "$o/compiler/nir/nir_builder_opcodes.h"
python3 util/process_shader_stats.py util/shader_stats.rnc util/shader_stats.xml > "$o/util/shader_stats.h"
mkdir -p "$o/intel/ds"
python3 intel/ds/intel_tracepoints.py -p "$PWD/util/perf" --utrace-hdr "$o/intel/ds/intel_tracepoints.h" --perfetto-hdr "$o/intel/ds/intel_tracepoints_perfetto.h" --utrace-src "$o/intel/ds/intel_tracepoints.c"
mkdir -p "$o/intel/compiler/gen"
python3 intel/compiler/gen/gen_opcodes_gen.py --public-header "$o/intel/compiler/gen/gen_opcodes.h" --private-header "$o/intel/compiler/gen/gen_opcodes_private.h" --code "$o/intel/compiler/gen/gen_opcodes.cpp"
python3 intel/dev/intel_device_info_serialize_gen_c.py "$o/intel/dev/intel_device_info_serialize.c"
)
python3 "$here/objects.py"
nm -g --defined-only real-iris/*iris_fence.c.o | grep ' T n150_iris_check3_v1$'
nm --defined-only libintel_noop_drm_shim.so | grep ' [tT] drm_shim_driver_init$'
nm -D --defined-only libintel_noop_drm_shim.so | grep ' T ioctl$'
for name in n150_shim_exec n150_shim_snapshot n150_shim_wait; do
    nm --defined-only partial/shim/libn150_noop.so | grep " [tT] ${name}$"
done
sha256sum real-iris/*.o libintel_noop_drm_shim.so partial/shim/libn150_noop.so probe
./probe
echo 'Partial CPU fixture only. Full Mesa, transport and noop/check.sh still required.'
