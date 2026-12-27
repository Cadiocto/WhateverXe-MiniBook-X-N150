#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run only in Linux userspace. No network, activation or firmware operations.
# Usage: bash 05-LINUX.sh focus|full REPO RESTORED_TL10 KIT NEW_OUTPUT
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1 ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
export CARGO_BUILD_JOBS=1 CARGO_NET_OFFLINE=true
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
unset GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
[[ $# == 5 && -n "$5" && $(uname -sm) == 'Linux x86_64' ]] || { echo 'Usage on Linux x86-64: bash 05-LINUX.sh focus|full REPO RESTORED_TL10 KIT NEW_OUTPUT' >&2; exit 2; }
mode=$1
[[ $mode == focus || $mode == full ]] || exit 2
repo=$(realpath -e "$2")
work=$(realpath -e "$3")
kit=$(realpath -e "$4")
out=$(realpath -m "$5")
v=$repo/gpu-n150/run012/tl11
base=$work/basekit/base
ten=$work/candidate
inputs=$kit/input/inputs
for p in "$repo" "$work" "$kit"; do
    [[ "$out" != "$p" && "$out" != "$p/"* && "$p" != *[[:space:]]* ]] || exit 2
done
[[ "$out" != *[[:space:]]* && -f "$inputs/headers.tar.xz" && -d "$base/work/A0" && -d "$ten/A1" ]]
git -C "$repo" merge-base --is-ancestor d1238e1511c5e516381eedde1383f32ddeae0f1a HEAD
mkdir -- "$out"
mkdir "$out/tmp"
export TMPDIR="$out/tmp"
cd "$out"
git -C "$repo" rev-parse HEAD 'HEAD^{tree}' > revision.txt
git -C "$repo" status --porcelain >> revision.txt
echo "Log in $out/$mode.log"
if [[ $mode == focus ]]; then
    {
        python3 -IB "$v/stage.py" "$ten" "$out/work"
        for a in A0 A1; do
            echo "$a"
            bash "$v/kernel/private.sh" "$out/work/$a"
            bash "$v/kernel/poststop.sh" "$out/work/$a"
            python3 -IB "$v/kernel/poststop-mutants.py" "$out/work/$a"
        done
    } > focus.log 2>&1
else
    bash "$v/integrate.sh" "$base" "$ten" "$out/integration" "$inputs" full >full.log 2>&1
    grep -F 'TL11 Linux-only tests complete.' full.log
fi
tail -n 8 "$mode.log"
echo 'Linux host only. No claim about native OpenIndiana or hardware execution.'
