#!/bin/bash
# Linux-only. Supply clean c893, TL11 patched Gate, tests/gate/retire, NEW.
# Check both compile profiles and run the actual transfer body against RAM.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
v=$(dirname "$(realpath "$0")")
clean=$(realpath "$1")
u=$clean/usr/src/uts
overlay=$(realpath "$2")/usr/src/uts
t=$(realpath "$3")
out=$(realpath -m "$4")
mkdir "$out"
cd "$out"
for path in usr/src/uts/intel/io/vgatext/vgatext.c usr/src/uts/intel/vgatext/Makefile; do
    mkdir -p "$(dirname "$path")"
    cp "$clean/$path" "$path"
done
p=usr/src/uts/intel/io/vgatext/vgatext.c
test "$(git hash-object "$p")" = b18a3707176034e42837f041bd0702fdf3ac3a65
test "$(git hash-object usr/src/uts/intel/vgatext/Makefile)" = a5da63654f4df5982b5b9679b98efffd2dfc7cf2
patch --batch -p1 --fuzz=0 < "$v/console.diff"
patch --batch -p1 --fuzz=0 < "$v/../../tl12/owner/owner.diff"
cp "$p" prior.c
patch --batch -p1 --fuzz=0 < "$v/../../tl13/platform/bar-console.diff"
echo "f01a6884272c70b05828c30b035ba20bfc454514f6802ed4407adf67c11a4fe6  $p" | sha256sum --quiet -c -
patch --batch -p1 --fuzz=0 < "$v/../../tl13/platform/session.diff"
echo "58705eb98ae4b776aa07dd85f7cb1b54119c7f3467813b450971a28718e1cb74  $p" | sha256sum --quiet -c -
patch --batch -p1 --fuzz=0 < "$v/../../tl13/platform/preopen.diff"
echo "72aa399f234c2f2c2791bff0e6daa9343ca8cd8f22e07fd9884ddd6ef01059d6  $p" | sha256sum --quiet -c -
patch --batch -p1 --fuzz=0 < "$v/../../tl13/platform/valid.diff"
echo "7b8b9c5e88059f4c1f721421b204d54c6a42420484e224e6da262dcf6553450f  $p" | sha256sum --quiet -c -
f=(-Werror -O1 -m64 -std=gnu11 -ffreestanding -fno-builtin -nostdinc
   -Ulinux -U__linux__ -U__linux -D_KERNEL -D_MACHDEP -D_DDI_STRICT
   -D__illumos__ -D__sun -D__SVR4 -D_ASM_INLINES -D_SYSCALL32
   -D_SYSCALL32_IMPL -D_ELF64 -I"$t/generated" -I"$overlay/common"
   -I"$overlay/i86pc" -I"$u/intel" -I"$u/common" -I"$u/i86pc"
   -I"$u/../common" -I"$u/../include" -I"$u/i86pc/io/gfx_private")
gcc "${f[@]}" -c "$p" -o stock.o
if nm -g stock.o | grep -E 'lkpi_|npe_'; then exit 1; fi
f+=(-DNPE_PCI_LIFETIME_AUDIT -DIMMU_PCI_CONTEXT_AUDIT -DIMMU_NPE_RETIRE
   -DNPE_VGATEXT_OWNER)
gcc "${f[@]}" -c "$p" -o private.o
gcc "${f[@]}" -E -P "$p" -o private.i
gcc "${f[@]}" -E -P prior.c -o prior.i
nm -g private.o | grep -E 'lkpi_|npe_' > ownership
diff -u <(printf '%s\n' lkpi_npe_accept lkpi_npe_cancel lkpi_npe_data_alloc lkpi_npe_data_discard lkpi_npe_drain_command lkpi_npe_prepare lkpi_npe_probe_check3 lkpi_npe_receipt_v1 lkpi_npe_shutdown lkpi_npe_submit npe_display_isolate vgatext_npe_check3 vgatext_npe_service vgatext_npe_session vgatext_npe_transfer) \
    <(awk '{print $NF}' ownership | sort)
nm -g "$t/npe.o" | grep ' T npe_display_isolate$'
# Skip c893's module loader and unrelated ioctl dispatch. Retain the actual
# preprocessed private functions, data layout and inline atomics unchanged.
python3 -IB - "$v/console.c" <<'PY'
from pathlib import Path
import sys
for src,out in (("prior.i","control.c"), ("private.i","test.c")):
    s = Path(src).read_text()
    a = s.index("static int vgatext_open(")
    b = s.index("struct vgatext_softc {", a)
    c = s.index("static void *vgatext_softc_head;", b) + len("static void *vgatext_softc_head;")
    d = s.index("static boolean_t\nvgt_enter(", c)
    e = s.index("static int\nvgatext_attach(", d)
    Path(out).write_text(s[:a]+"static struct dev_ops vgatext_ops;\n"+
                               s[b:c]+"\n"+s[d:e]+Path(sys.argv[1]).read_text())
PY
flags=(-Werror -O1 -m64 -std=gnu11 -fno-builtin -ffreestanding -fno-pie -no-pie
    -I"$v/../../../tests/fixtures" -fsanitize=address,undefined -fno-omit-frame-pointer)
gcc "${flags[@]}" -DTL13_PRIOR control.c -o control
./control
gcc "${flags[@]}" test.c -o console
./console
