#!/bin/bash
set -e
u=$1/usr/src/uts
shift
gcc -fsyntax-only -std=gnu99 -nostdinc -ffreestanding -m64 -D_KERNEL -U__linux__ -Ulinux -U__linux -D__sun -D__sun__ -D__SVR4 -D_KERNEL_BUILD -I$u/../head -D__amd64 -D__x86 -D_MACHDEP -I$u/intel -I$u/i86pc -I$u/common -I$u/../common -I$u/../common/acpica/include -I$u/../common/crypto -I$u/../common/zlib -Werror=implicit-function-declaration "$@"
