#!/usr/bin/env bash
# Linux RAM test only. The caller supplies one pinned local input and a new directory.
set -euo pipefail
export LC_ALL=C GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
unset GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
[[ $# == 2 && -n "$1" && -n "$2" ]] || { echo 'Usage: bash check.sh INPUT NEW_DIRECTORY' >&2; exit 2; }
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo 'Linux x86-64 only' >&2; exit 2; }
v=$(dirname "$(realpath "$0")")
repo=$(realpath "$v/../../..")
p=$(realpath "$1")
out=$(realpath -m "$2")
[[ -f "$p" && "$out" != *[[:space:]]* && "$out" != "$repo" && "$out" != "$repo/"* ]] ||
    { echo 'Use a file and a new output directory outside this checkout, without spaces' >&2; exit 2; }
expect=58ce1c4f8cd1f4e554d26a15e2b8bbf61aaf5f0aa743be8f8b8834f488a11bc1
sha=$(sha256sum < "$p" | cut -d ' ' -f1)
case "$sha" in
    "$expect") kind=tar ;;
    9c25dbe4a3d044960a25dbd5f25abb79e4513b7291a8bfe33b3588ff595e9f56) kind=task ;;
    c241f303ea657d02d327cba76361d33bb429c5e5cfb36f5cdaff4dec0233ffce) kind=results ;;
    *) echo 'Unrecognized input SHA-256' >&2; exit 1 ;;
esac
mkdir -- "$out"
cd "$out"
case "$kind" in
    tar) cp -- "$p" inputs.tar.gz ;;
    task) unzip -p "$p" inputs/inputs.tar.gz > inputs.tar.gz ;;
    results) unzip -p "$p" input/inputs/inputs.tar.gz > inputs.tar.gz ;;
esac
echo "$expect  inputs.tar.gz" | sha256sum -c -
mkdir view view/inputs tests
tar --no-same-owner -C view/inputs -xzf inputs.tar.gz
python3 -IB "$v/../tl07/stage.py" view/inputs/pair view/inputs/gate tl07
python3 -IB "$v/../tl09/stage.py" tl07 tl09
python3 -IB "$v/../tl10/stage.py" tl09 view/work
bash "$v/../tl07/gate/check.sh" "$out/view/inputs/tools" "$out/view/work" "$out/tests/gate"
bash "$v/post-owner.sh" "$repo" "$out" "$out/post-owner" | tee post-owner.log
[[ $(grep -c '^phase=' post-owner.log) == 16 ]]
echo 'TL10 baseline: 4 empty controls, 12 refused changes. RAM only. Hardware HOLD.'
