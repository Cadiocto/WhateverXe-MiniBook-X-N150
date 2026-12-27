#!/bin/bash
# Linux Xvfb only. Never use the invoking user's display.
set -euo pipefail
unset DISPLAY WAYLAND_DISPLAY
v=$(dirname "$(realpath "$0")")
out=$(realpath -m "$1")
mkdir "$out"
gcc -std=gnu11 -Wall -Wextra -Werror -O2 "$v/present.c" -lXpresent -lXrender -lX11 -o "$out/run"
"$out/run"
Xvfb -displayfd 3 -nolisten tcp -screen 0 1920x1200x24 -noreset 3>"$out/display" >"$out/Xvfb.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true' EXIT
for n in {1..300}; do
    if [[ -s "$out/display" ]]; then break; fi
    kill -0 "$server"
    sleep 0.1
done
read -r id < "$out/display"
[[ $id =~ ^[0-9]+$ ]]
DISPLAY=:$id timeout 120 "$out/run" --private-x
