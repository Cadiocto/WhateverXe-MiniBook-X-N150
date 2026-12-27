#!/bin/bash
# Linux-only comparison against pre-fix trees from the included bundle.
set -euo pipefail
export GIT_ALLOW_PROTOCOL=file ASAN_OPTIONS=detect_leaks=0
v=$(dirname "$(dirname "$(realpath "$0")")")
repo=$(git -C "$v" rev-parse --show-toplevel)
base=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
while read -r sha mode;do
    git -C "$repo" merge-base --is-ancestor "$sha" HEAD
    dest=$out/$mode
    mkdir -p "$dest/view"
    git -C "$repo" archive "$sha" gpu-n150/run012/tl10 gpu-n150/run012/tl06 gpu-n150/ci | tar -xf - -C "$dest"
    python3 -IB "$dest/gpu-n150/run012/tl10/stage.py" "$base/work" "$dest/view/work"
    ln -s "$base/inputs" "$dest/view/inputs"
    bash "$v/../tl07/gate/check.sh" "$base/inputs/tools" "$dest/view/work" "$dest/gate"
    bash "$v/platform/check.sh" "$dest/view" "$dest/gate" "$mode" | tee "$dest/log"
    case $mode in
        before-root) [[ $(grep -c 'admitted non-pristine domain' "$dest/log") == 8 ]];;
        before-watermark) [[ $(grep -c 'cached response' "$dest/log") == 4 ]];;
        before-late)
            [[ $(grep -Ec 'case (56|58|59) rc 0 ' "$dest/log") == 6 ]]
            [[ $(grep -c 'case 57 rc -5 idle 1 drain 1' "$dest/log") == 2 ]];;
    esac
done <<'REVS'
55c3fbe88789319418cf4f2e89680440dfbd6e4d before-root
909eb30049dcad22eeece48e74ceb77104314220 before-watermark
b6d99990c4fbe874c2d29264247d5c8149e29443 before-late
REVS
echo "Intermediate failures reproduced in historical trees only."
