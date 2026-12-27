#!/bin/bash
set -euo pipefail
repo=$(realpath "$1")
gate=$(realpath "$2")/usr/src
mode=$3
shift 3
src=$repo/usr/src
l=$src/uts/common/io/linuxkpi
u=$src/uts/intel/io/i915n
i=$src/contrib/linux/drivers/gpu/drm/i915
base=(-c -m64 -O2 -std=gnu11 -fno-strict-aliasing -fno-strict-overflow -ffreestanding -mcmodel=kernel -fno-pie -fno-pic -mno-red-zone -fms-extensions -funsigned-char -fno-builtin -Wall -Wno-unused-parameter -Wno-sign-compare -Wno-missing-field-initializers -Wno-unused-function -Wno-address-of-packed-member -Wno-format-truncation -Wno-override-init -Wno-comment -Wno-pointer-sign -Werror=implicit-function-declaration -Werror=incompatible-pointer-types -Werror=int-conversion -Werror=return-type -D_KERNEL -D_SYSCALL32 -D_SYSCALL32_IMPL -D_ELF64 -D_DDI_STRICT -Dsun -D__sun -D__SVR4 -D__illumos__ -D_ASM_INLINES -D__KERNEL__ -DMODULE -U__linux__ -U__linux -Ulinux -U__gnu_linux__ -U__unix__ -Uunix -nostdinc -I"$l/include" -I"$src/uts/common")
end=(-I"$gate/uts/intel" -I"$gate/uts/common" -I"$gate/uts/i86pc" -I"$gate/common" -I"$gate/include" -include "$l/include/linux/kconfig.h" -include "$l/include/lkpi/prologue.h")

path=$1
obj=$2
case "$mode" in
 linuxkpi*) more=(-I"$l/src" -I"$l/selftest");;
 drm_helpers*) more=(-DCONFIG_X86=1 -DCONFIG_X86_64=1 -I"$src/uts/common/io/drm_helpers/test" -I"$src/contrib/linux/include");;
 drm_kms) more=(-I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$src/contrib/linux/drivers/gpu/drm" -include "$u/config.h");;
 *) more=(-DI915 -I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$i" -I"$u/illumos" -include "$u/config.h")
 if [[ $mode == display ]];then more+=(-DI915N_DISPLAY);fi;;
esac
if [[ $4 == paired ]]; then
    base+=(-DNPE_PCI_LIFETIME_AUDIT -DIMMU_PCI_CONTEXT_AUDIT -DIMMU_NPE_RETIRE
           -I"$repo/../gate/usr/src/uts/common" -I"$repo/../gate/usr/src/uts/i86pc")
    if [[ $mode == linuxkpi* ]]; then more+=(-DLKPI_NPE_CHECKED_FREE -DLKPI_NPE_RETIRE); fi
else
    test "$4" = stock
fi
"${CC:-gcc}" "-ffile-prefix-map=$repo=/tmp/t3/all/${repo##*/}" "${base[@]}" -MD -MF "$obj.d" "-DKBUILD_MODNAME=\"${3}\"" "${more[@]}" "${end[@]}" "-DKBUILD_BASENAME=\"$(basename "$path" .c)\"" "$path" -o "$obj"
