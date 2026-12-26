#!/bin/bash
# Linux userspace only. No driver entry points, no kernel module linkage.
set -euo pipefail
# Only stack and static test data. No dynamic allocations in the harness.
export ASAN_OPTIONS=detect_leaks=0
[[ $# == 3 ]] || { echo "usage: $0 DRIVER_TREE GATE_HEADERS PROJECT_ROOT" >&2; exit 2; }
here=$(dirname "$(realpath "$0")")
repo=$(realpath "$1")
gate=$(realpath "$2")/usr/src
project=$(realpath "$3")
src=$repo/usr/src
l=$src/uts/common/io/linuxkpi
out=$(realpath "$(mktemp -d)")
trap 'rm -rf "$out"' EXIT
base=(-m64 -O1 -std=gnu11 -fno-strict-aliasing -fno-strict-overflow -ffreestanding -fno-pie -fno-pic -mno-red-zone -fms-extensions -funsigned-char -fno-builtin -ffunction-sections -fdata-sections -Wall -Wno-unused-parameter -Wno-sign-compare -Wno-missing-field-initializers -Wno-unused-function -Wno-address-of-packed-member -Wno-format-truncation -Wno-override-init -Wno-comment -Wno-pointer-sign -Wno-format -Werror=implicit-function-declaration -Werror=incompatible-pointer-types -Werror=int-conversion -Werror=return-type -D_KERNEL -D_SYSCALL32 -D_SYSCALL32_IMPL -D_ELF64 -D_DDI_STRICT -Dsun -D__sun -D__SVR4 -D__illumos__ -D_ASM_INLINES -D__KERNEL__ -DMODULE -U__linux__ -U__linux -Ulinux -U__gnu_linux__ -U__unix__ -Uunix -nostdinc -I"$l/include" -I"$src/uts/common" -I"$out" -I"$l/src" -I"$gate/uts/intel" -I"$gate/uts/common" -I"$gate/uts/i86pc" -I"$gate/common" -I"$gate/include" -include "$l/include/linux/kconfig.h" -include "$l/include/lkpi/prologue.h" '-DKBUILD_MODNAME="linuxkpi"' '-DKBUILD_BASENAME="cfgfault"')
u=$src/uts/intel/io/i915n
i=$src/contrib/linux/drivers/gpu/drm/i915
base+=(-g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
base+=(--param=asan-globals=0)
srcfile=usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c
# Only edit a temporary copy. Include this copy before the tree's lkpi_pci.c.
mkdir -p "$out/$(dirname "$srcfile")"
cp "$repo/$srcfile" "$out/$srcfile"
cd "$out"
git init -q
case "$(git hash-object "$srcfile")" in
    7ed5c90063dd2d2f9de2a97f1c402194975b3268) ;;
    a553deffd13d0fd9640b2499e6f7640f42b13d12) git apply -R "$here/cfg-fma-stop.diff" ;;
    *) echo "Unexpected lkpi_pci.c revision" >&2; exit 1 ;;
esac
[[ $(git hash-object "$srcfile") == 7ed5c90063dd2d2f9de2a97f1c402194975b3268 ]]
cp "$srcfile" baseline.c
git apply --check "$here/cfg-fma-stop.diff"
gcc "${base[@]}" -Wno-parentheses -Wno-unused-variable -Wno-unused-value -DI915 -I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$i" -I"$u/illumos" -include "$u/config.h" -c "$here/submission.c" -o i915.o
for state in before intermediate fixed; do
    cp baseline.c "$srcfile"
    if [[ $state == intermediate ]]; then git apply "$here/intermediate.diff"; fi
    if [[ $state == fixed ]]; then git apply "$here/cfg-fma-stop.diff"; fi
    cp "$srcfile" lkpi_pci.c
    gcc "${base[@]}" -DLKPI_NPE_RETIRE -no-pie -Wl,--gc-sections "$here/cfg.c" i915.o -o check
    ./check "$state"
done
[[ $(git hash-object "$srcfile") == a553deffd13d0fd9640b2499e6f7640f42b13d12 ]]
# Exercise the stock (no nexus extension) branch as well.
gcc "${base[@]}" -c "$srcfile" -o default.o
nm -u default.o >imports
if grep -q i_ddi_npe_retire imports; then exit 1; fi
echo 'PASS host compile without LKPI_NPE_RETIRE, no private NPE import'

# Old project fixture executes real functions from this copy. Keep the
# project tree read-only, regardless of which fixture revision is present.
tests=gpu-n150/tests
mkdir -p "$tests/tl01"
cp "$project/$tests/tl01/"{ddi.h,fixture.h,owner.c} "$tests/tl01/"
cp "$project/$tests/test_lkpi_busmaster_integration_patch.py" "$tests/"
case "$(git hash-object "$tests/tl01/fixture.h")" in
    c2f3c38372e3905c3d673a7f930590b206b19ed9) git apply "$here/fixture.diff" ;;
    dcddb9b0038516fcd3b4457e916e50e3b27e8856) ;;
    *) echo "Unexpected project fixture" >&2; exit 1 ;;
esac
[[ $(git hash-object "$tests/tl01/fixture.h") == dcddb9b0038516fcd3b4457e916e50e3b27e8856 ]]
python3 -IB "$tests/test_lkpi_busmaster_integration_patch.py" "$out"
git apply -R "$here/cfg-fma-stop.diff"
cmp "$srcfile" baseline.c
echo 'PASS forward and reverse source compare'
