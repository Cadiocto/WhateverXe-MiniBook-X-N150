#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Read local copies of original Actions artifacts. Never execute guest code.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
dir=$(realpath -e "${1:?original artifact directory}")
out=$(realpath -m "${2:?fresh output directory}")
ddx=$(realpath -e "${3:?stock ROTFB 12 ELF}")
cd "$(dirname "$(realpath "$0")")"/../..
root=$(git rev-parse --show-toplevel)
run=52557039473
source=4d4514bf2bc1f37e8be359e635324313af4f2a8c
mkdir "$out"
args=(--repo "$root" --head "$source" --review-head "$source" --run "$run"
    --attempt 1 --index "$dir/artifacts.json" --archives "$dir")
if [[ ${4:-} == --paired-only ]]; then
    python3 -IB tl11/package/review.py check-profile "${args[@]}" --profile paired | tee "$out/profile.txt"
    python3 -IB tl13/native/profile14.py "$dir" > "$out/paired.json"
    echo 'Single profile only. No full review. HOLD.'
    exit 0
fi
[[ $# == 3 ]]
image=$out/native14-review.zip
python3 -IB tl11/package/review.py build "${args[@]}" --out "$image" | tee "$out/build.txt"
digest=$(sha256sum "$image" | cut -d' ' -f1)
python3 -IB tl11/package/review.py verify "$image" "$digest"
python3 -IB tl13/native/entry.py "$image" "$digest" > "$out/entry.json"
python3 -IB tl13/return/compose.py "$dir" "$image" "$digest" "$ddx" > "$out/compose.json"
python3 -IB tl13/native/profile14.py "$dir" "$image" "$digest" > "$out/adln.json"
python3 -IB tl13/gen12/linked.py "$dir" "$image" "$digest" > "$out/pci.json"
work=$(mktemp -d)
trap 'git -C "$root" worktree remove "$work/request"; rmdir "$work"' EXIT
git -C "$root" worktree add -q --detach "$work/request" "$source"
q=$work/request/gpu-n150/run012/tl12/qualify.py
cmp "$q" tl12/qualify.py
cmp "${q%/*}/client/review.py" tl12/client/review.py
python3 -IB - "$q" "$dir" "$image" "$digest" > "$out/qualify.json" <<'PYTHON'
import runpy, sys
from pathlib import Path
sys.path.insert(0, str(Path('tl11/package').resolve()))
import review
if Path(review.__file__).resolve() != Path('tl11/package/review.py').resolve():
    raise RuntimeError('unexpected CTF analyzer')
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
PYTHON
(cd "$out" && sha256sum *.txt *.json *.zip >SHA256SUMS.txt && sha256sum --check SHA256SUMS.txt)
echo 'Native static review only. Hardware HOLD.'
