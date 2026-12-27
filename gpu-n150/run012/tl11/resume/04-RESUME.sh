#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux-only replay of the TL11 checkpoint. No network, installation on target or GPU access.
set -euo pipefail
export LC_ALL=C CARGO_BUILD_JOBS=1 CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
unset GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
[[ $# == 3 && -n "$3" ]] || { echo 'Usage: bash 04-RESUME.sh REPO INPUT_ZIP NEW_DIR' >&2; exit 2; }
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo 'Linux x86-64 required' >&2; exit 2; }
h=$(dirname "$(realpath "$0")")
repo=$(realpath "$1")
input=$(realpath "$2")
root=$(realpath -m "$3")
v="$repo/gpu-n150/run012/tl11"
[[ -f "$input" && -f "$v/integrate.sh" && "$root" != "$repo" && "$root" != "$repo/"* ]]
[[ "$root" != *[[:space:]]* && "$repo" != *[[:space:]]* ]]
git -C "$repo" merge-base --is-ancestor 715b38bb57d08a5d1dc170ecdfd2d223a1397fab HEAD
sha() { sha256sum < "$1" | cut -d ' ' -f1; }
task=9c25dbe4a3d044960a25dbd5f25abb79e4513b7291a8bfe33b3588ff595e9f56
review=fda752409a642732d005f15532b077059e01ac2f09b909ab85d731fb6b2c7699
inner=c241f303ea657d02d327cba76361d33bb429c5e5cfb36f5cdaff4dec0233ffce
hash=$(sha "$input")
case "$hash" in
    "$task"|"$review"|"$inner") ;;
    *) echo 'Unknown input SHA-256' >&2; exit 2 ;;
esac
mkdir -- "$root"
cd "$root"
mkdir tmp
export TMPDIR="$root/tmp"
printf 'Log: %s/run.log\n' "$root"
main() {
    git -C "$repo" rev-parse HEAD 'HEAD^{tree}'
    git -C "$repo" status --short
    printf 'Input SHA-256 %s\n' "$hash"
    df -h "$root"
    if [[ "$hash" == "$task" ]]; then
        unzip -q "$input" -d task
        bash task/restore.sh "$root/w"
        base="$root/w/base"
        inputs="$root/task/inputs"
        ten="$root/ten"
        python3 -IB "$v/../tl10/stage.py" "$base/work" "$ten"
    else
        if [[ "$hash" == "$review" ]]; then
            unzip -p "$input" OI-N150-GPU-RUN012-TL10-RESULTS-RU.zip > tl10.zip
            input="$root/tl10.zip"
        fi
        [[ $(sha "$input") == "$inner" ]]
        unzip -q "$input" -d kit
        (cd kit && sha256sum --quiet -c SHA256SUMS.txt)
        bash kit/restore.sh "$root/w"
        base="$root/w/basekit/base"
        inputs="$root/kit/input/inputs"
        ten="$root/w/candidate"
        if [[ $(rustc --version 2>/dev/null || true) != 'rustc 1.97.0-nightly (e8e4541ff 2026-04-15)' ]] || ! command -v cargo >/dev/null; then
            bash kit/toolchain.sh "$root/rust"
            export PATH="$root/rust/prefix/bin:$PATH"
        fi
    fi
    printf 'BASE=%q\nTEN=%q\nINPUTS=%q\n' "$base" "$ten" "$inputs"
    rustc --version
    cargo --version
    [[ $(rustc --version) == 'rustc 1.97.0-nightly (e8e4541ff 2026-04-15)' ]] || { echo 'Check tl09/rust.sh and compiler inputs' >&2; exit 2; }
    echo 'Start TL11 integration'
    bash "$v/integrate.sh" "$base" "$ten" "$root/integration" "$inputs" full
    view="$root/integration/view"
    tests="$root/integration/tests"
    echo 'Repeat desktop checks with the TL11 kernel headers'
    bash "$v/desktop/check.sh" "$view" "$root/desktop-current"
    bash "$v/../tl09/build.sh" "$view" "$root/stock" "$inputs/cargo.tar.gz"
    bash "$v/../tl10/paired.sh" "$view" "$root/paired"
    bash "$v/../tl10/verify-links.sh" "$root/stock" "$root/paired" "$tests"
    bash "$h/05-ABI.sh" "$root/stock" "$root/paired" "$tests"
    for profile in stock paired; do
        python3 -IB "$v/native/prepare.py" "$ten" "$root/plan-$profile" "$profile"
    done
    echo 'Linux replay complete. Plans only. Native build and Intel execution unverified.'
}
main > "$root/run.log" 2>&1
tail -n 5 "$root/run.log"
