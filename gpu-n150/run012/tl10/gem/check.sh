#!/usr/bin/env bash
# Linux only. CANDIDATE RETIRE C893 HEADERS NEW_DIR
set -euo pipefail
export LC_ALL=C
v=$(dirname "$(realpath "$0")")
old="$v/../../tl09/gem"
root=$(realpath "$1")
retire=$(realpath "$2")
seg=$(realpath "$3")
headers=$(realpath "$4")
out=$(realpath -m "$5")
mkdir "$out"
cp "$retire/sunddi.i" "$out/"
bash "$old/unload.sh" "$out" "$seg" "$headers"
sha256sum "$out/sunddi.i" "$root/ddi/crates/ddi-sys/src/devmap.rs"
python3 -IB "$v/gen.py" "$root" "$old" "$out" "$seg" "$headers"
for profile in historical corrected; do
    echo "$profile fixture"
    python3 -IB "$out/$profile/paired.py" "$root" "$out"
done
