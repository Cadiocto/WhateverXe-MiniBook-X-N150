#!/bin/bash
# Linux test display only, isolated from the owner's desktop.
set -euo pipefail
export PATH=/usr/bin:/bin
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
out=$(realpath -m "${1:?output directory}")
cd "$(dirname "$0")/../.."
x=$(mktemp -d)
disp=86
while [ -e "/tmp/.X$disp-lock" ];do disp=$((disp+1));done
export XAUTHORITY="$x/auth" DISPLAY=127.0.0.1:$disp
touch "$XAUTHORITY"; chmod 600 "$XAUTHORITY"; xauth add "$DISPLAY" . "$(mcookie)"
/usr/lib/xorg/Xorg ":$disp" -nolisten local -nolisten unix -listen tcp -auth "$XAUTHORITY" -noreset -logfile "$x/Xorg.log" >"$x/start" 2>&1 &
id=$!
trap 'kill "$id" 2>/dev/null || true; wait "$id" || true; rm -rf -- "$x"' EXIT
for i in {1..100};do if xdpyinfo >"$x/display" 2>/dev/null;then break;fi;sleep 0.1;done
test -s "$x/display" || { tail "$x/start";exit 1; }
for scale in 1 1.25;do
    OUT="$out/$scale" GDK_DPI_SCALE=$scale bash ax101-run217/review/gui-tests.sh
done
printf "GTK_PNG=%s\n" "$(find "$out" -name '*.png'|wc -l)"
if [ -n "${AX62_KIT:-}" ];then
    unzip -q "$AX62_KIT/AX101-RUN217-RC5-TL74-Installer.zip" -d "$x/installer"
    for payload in ax101-run217/app "$x/installer/AX101-RUN217-Installer/app";do
        timeout 40 python3 -IB ax101-run217/tests/gtk62.py "$payload"
        timeout 40 python3 -IB ax101-run217/tests/gtk64.py "$payload"
        timeout 40 python3 -IB ax101-run217/tests/gtk70.py "$payload"
        timeout 40 python3 -IB ax101-run217/tests/gtk74.py "$payload"
    done
fi
