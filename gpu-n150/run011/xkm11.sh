#!/bin/sh
# Private Xorg adapter. The last argument must be a flat name in the private directory.
set -eu
root=/var/tmp/oi-gpu.native/components/relocated9
out=
seen=no
for arg do
    out=$arg
    if [ "$arg" = "-R$root/share/X11/xkb" ]; then seen=yes; fi
done
test "$seen" = yes
test "${out%/*}" = "$root/var/xkb"
case "${out##*/}" in
    *.xkm) ;;
    *) exit 70 ;;
esac
test -w "$root/var/xkb"
test -f "$root/share/X11/xkb/rules/evdev"
printf '%s\n' "$root/bin/xkbcomp.real" "$@" >> "$root/home/compiler.log"
"$root/bin/xkbcomp.real" -I "-I$root/share/X11/xkb" "$@"
test -s "$out"
if [ -f "$root/home/generated.xkm" ]; then
    if ! cmp "$out" "$root/home/generated.xkm"; then
        cp "$out" "$root/home/mismatch.xkm"
        exit 1
    fi
else
    cp "$out" "$root/home/generated.xkm"
fi
