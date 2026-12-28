#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Rebuild the static review from exactly one attempt. Do not boot or load it.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
[[ $# == 5 && $(uname -sm) == 'Linux x86_64' ]] || exit 2
w=$(dirname "$(realpath "$0")")
v=$(realpath "$w/../tl11")
root=$(realpath "$w/../../..")
cd "$root"
d=$(realpath -e "$1")
out=$(realpath -m "$2")
run=$3
head=$4
review=$5
[[ "$run" =~ ^[0-9]+$ && "$head" =~ ^[0-9a-f]{40}$ && "$review" =~ ^[0-9a-f]{40}$ ]]
mkdir "$out"
args=(--repo "$root" --head "$head" --review-head "$review" --run "$run" --attempt 1
      --index "$d/artifacts.json" --archives "$d")
for p in paired stock; do
    python3 -IB "$v/package/review.py" check-profile "${args[@]}" --profile "$p" > "$out/$p.txt"
done
z="$out/review.zip"
python3 -IB "$v/package/review.py" build "${args[@]}" --out "$z" > "$out/build.txt"
hash=$(sha256sum "$z" | cut -d' ' -f1)
python3 -IB "$v/package/review.py" verify "$z" "$hash" > "$out/verify.txt"
python3 -IB "$v/package/calls.py" --repo "$root" --archives "$d" --review "$z" --sha256 "$hash" > "$out/calls.json"
python3 -IB "$w/qualify.py" "$d" "$z" "$hash" > "$out/routes.json"
python3 -IB "$w/static_summary.py" "$z" "$hash" > "$out/static.json"
python3 -IB "$v/package/test_image.py" "$z" "$hash"
for check in "$v/package"/test_{review,calls,return_review}.py "$w/test_qualify.py"; do
    python3 -IB "$check"
done
echo "$hash  review.zip"
echo "Static checks only. Physical execution HOLD."
