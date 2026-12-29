#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Original Actions artifacts only. Never boot, install or load guest code.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$(realpath "$0")")"/../..
root=$(git rev-parse --show-toplevel)
run=52463195996
source=32e131c01a6a6b80cf5f8116a2205ac905c447c1
review=20b382c63bb5f835250985169ed6879f72e6c682
dir=$(realpath -e "${1:?original artifact directory}")
out=$(realpath -m "${2:?fresh output directory}")
mkdir "$out"
args=(--repo "$root" --head "$source" --review-head "$review" --run "$run"
    --attempt 1 --index "$dir/artifacts.json" --archives "$dir")
if [[ ${3:-} == --paired-only ]]; then
    python3 -IB tl11/package/review.py check-profile "${args[@]}" --profile paired | tee "$out/profile.txt"
    python3 -IB tl13/native/adln.py "$dir" --paired-only >"$out/paired.json"
    echo 'Single profile only. No full review. HOLD.'
    exit 0
fi
[[ $# == 2 ]]
image=$out/native13-review.zip
python3 -IB tl11/package/review.py build "${args[@]}" --out "$image" | tee "$out/build.txt"
digest=$(sha256sum "$image" | cut -d' ' -f1)
python3 -IB tl11/package/review.py verify "$image" "$digest"
# The client changed independently after the native trigger. Use a detached
# worktree at the exact trigger, otherwise the historical manifest must fail.
work=$(mktemp -d)
trap 'git -C "$root" worktree remove "$work/request"; rmdir "$work"' EXIT
git -C "$root" worktree add -q --detach "$work/request" "$source"
q=$work/request/gpu-n150/run012/tl12/qualify.py
# The client and its build script must match the request. The independent
# reader must also understand the BAR4 layout introduced before that request.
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
python3 -IB tl13/gen12/linked.py "$dir" "$image" "$digest" > "$out/pci.json"
python3 -IB tl13/native/adln.py "$dir" --review "$image" "$digest" > "$out/adln.json"
python3 -IB tl13/return/test_profile_root.py "$image" "$digest" > "$out/profile-root.txt"
(cd "$out" && sha256sum *.txt *.json *.zip >SHA256SUMS.txt && sha256sum --check SHA256SUMS.txt)
echo 'Native static review only. Hardware HOLD.'
