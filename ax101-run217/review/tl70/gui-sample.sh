#!/bin/bash
# Linux test display only, isolated from the owner's desktop.
set -euo pipefail
export PATH=/usr/bin:/bin
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
out=$(realpath -m "${1:?output directory}")
tools=$(cd "$(dirname "$0")" && pwd)
root=$(realpath "${2:?source ax101-run217}")
cd "$root"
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
for name in gtk64 gtk70 gtk217;do
    arg="$root/app"
    if test "$name" = gtk217;then arg="$x/shots";fi
    GTK_THEME=Adwaita timeout 60 python3 -IB "$tools/observe.py" "$root" "$out/$name.json" "tests/$name.py" "$arg" >"$out/$name.log" 2>&1 || { tail "$out/$name.log";exit 1; }
    echo "$name PASS"
done
