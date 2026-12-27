#!/bin/bash
# Linux x86-64 only. Rebuild an offline review kit from verified local inputs.
# Usage: bash package.sh TASK10.zip TL09-RESULTS.zip GATE_C893 NEW_DIRECTORY
# No network, native build, device operations, boot or installation targets.
set -euo pipefail
export LC_ALL=C GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
export CARGO_BUILD_JOBS=1 CARGO_NET_OFFLINE=true ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
[[ $(uname -s) == Linux && $(uname -m) == x86_64 && $# == 4 ]]
v=$(dirname "$(realpath "$0")")
repo=$(git -C "$v" rev-parse --show-toplevel)
branch=agent/oi-intel-n150-gpu
ref=refs/heads/$branch
test "$(git -C "$repo" symbolic-ref HEAD)" = "$ref"
test "$(git -C "$repo" rev-parse --is-shallow-repository)" = false
test -z "$(git -C "$repo" status --porcelain)"
git -C "$repo" merge-base --is-ancestor 590d6444c7d9c3186b957f6fb3c5d45bd9bdc800 HEAD
git -C "$repo" diff --exit-code 6380717a6b2ee6aaf3551e1cf7515ae95dcdeb9b HEAD -- .github gpu-n150/ci gpu-n150/run012 ':!gpu-n150/run012/tl10/package.sh' ':!gpu-n150/run012/tl10/RESULTS-RU.md'
in=$(realpath "$1")
old=$(realpath "$2")
gate=$(realpath "$3")
root=$(realpath -m "$4")
[[ $root != "$repo"/* && $root != *[[:space:]]* ]]
echo "9c25dbe4a3d044960a25dbd5f25abb79e4513b7291a8bfe33b3588ff595e9f56  $in" | sha256sum -c -
echo "c8a71a91ac43fc3f6162af08fe1ee6bf3eb8a8d47bb0db330f37d2c1fffd5e19  $old" | sha256sum -c -
mkdir "$root"
cd "$root"
pkg=$root/kit
mkdir -p kit/evidence kit/journals
unzip -q "$in" -d kit/input
task=$pkg/input
(cd "$task" && sha256sum --quiet -c SHA256SUMS.txt)
test "$(cat "$task/HEAD")" = e6f939f526f16ba18bf3378639f7bfdcc16fa185
git -C "$repo" rev-parse HEAD >kit/HEAD
git -C "$repo" rev-parse 'HEAD^{tree}' >kit/TREE
git -C "$repo" bundle create "$pkg/project.bundle" "$ref"
git -C "$repo" bundle verify "$pkg/project.bundle"
git -C "$repo" log --format='%H %T %P %aI %s' "$(cat "$task/HEAD")..HEAD" > kit/evidence/history.txt
cp -a "$v" kit/patches
cp "$v/RESULTS-RU.md" kit/01-REPORT-RU.md
while read -r p; do mkdir -p "kit/journals/$(dirname "$p")"; cp "$repo/$p" "kit/journals/$p"; done < "$task/journals.lst"
mkdir -p kit/inputs/rust
cp "$task/toolchain.sh" kit/
cp "$task/evidence/rust-install.log" kit/evidence/
for c in rustc rust-std cargo;do
    f=inputs/rust/$c-nightly-x86_64-unknown-linux-gnu.tar.xz
    unzip -p "$old" "$f" >"kit/$f"
done
awk '{print $2}' "$v/recovery/sources.sha1" > paths
tar -C "$gate" -cJf kit/inputs/c893.tar.xz -T "$root/paths"
cat >kit/restore.sh <<'RESTORE'
#!/bin/bash
set -euo pipefail
export LC_ALL=C GIT_ALLOW_PROTOCOL=file GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
pkg=$(dirname "$(realpath "$0")")
dst=$(realpath -m "$1")
cd "$pkg"
sha256sum --quiet -c SHA256SUMS.txt
mkdir "$dst"
git clone -q --branch agent/oi-intel-n150-gpu "$pkg/project.bundle" "$dst/repo"
git -C "$dst/repo" remote remove origin
git -C "$dst/repo" fsck --full --strict
test "$(git -C "$dst/repo" rev-parse HEAD)" = "$(cat HEAD)"
test "$(git -C "$dst/repo" rev-parse 'HEAD^{tree}')" = "$(cat TREE)"
while read -r p; do cmp "journals/$p" "$dst/repo/$p"; done < input/journals.lst
bash input/restore.sh "$dst/basekit"
python3 -IB input/entry.py "$dst/basekit/base/work"
v=$dst/repo/gpu-n150/run012/tl10
diff -qr patches "$v"
python3 -IB "$v/stage.py" "$dst/basekit/base/work" "$dst/candidate"
diff -qr sources "$dst/candidate"
RESTORE
cat >kit/00-START-RU.md <<'INSTRUCTIONS'
# Восстановление TL10 в Linux x86-64

Это повторная упаковка. В evidence входят результаты её собственного прогона.
Из распакованного каталога на разделе с разрешением выполнения без пробелов:

```bash
set -euo pipefail
root=$(mktemp -d)/tl10
bash restore.sh "$root"
bash toolchain.sh "$root/rust"
export PATH="$root/rust/prefix/bin:$PATH" CARGO_BUILD_JOBS=1 ASAN_OPTIONS=detect_leaks=0
v="$root/repo/gpu-n150/run012/tl10"
bash "$v/recovery/check.sh" "$PWD/inputs/c893.tar.xz"
bash "$v/check.sh" "$root/basekit/base" "$root/test" "$PWD/input/inputs" full
```

Команды полного повторения матриц в patches/README-RU.md. BASE равен $root/basekit/base, INPUTS равен $PWD/input/inputs, NEW равен $root/test. Остальные выходы требуют новых каталогов. CHECK-1 и аппаратный доступ закрыты.
INSTRUCTIONS
bash "$task/restore.sh" "$root/basekit" >kit/evidence/base.log 2>&1
base=$root/basekit/base
python3 -IB "$v/stage.py" "$base/work" "$pkg/sources" >kit/evidence/trees.log
bash kit/toolchain.sh "$root/rust" >kit/evidence/tools.log 2>&1
export PATH="$root/rust/prefix/bin:$PATH"
(
    bash "$v/recovery/check.sh" "$pkg/inputs/c893.tar.xz"
    bash "$v/platform/history.sh" "$base" "$root/history"
    bash "$v/check.sh" "$base" "$root/check" "$task/inputs" full
    bash "$v/../tl09/build.sh" "$root/check/view" "$root/stock" "$task/inputs/cargo.tar.gz"
    bash "$v/paired.sh" "$root/check/view" "$root/paired"
    bash "$v/verify-links.sh" "$root/stock" "$root/paired" "$root/check/tests"
    for p in stock paired;do python3 -IB "$v/native/prepare.py" "$base/work" "$root/$p-plan" "$p";done
) >kit/evidence/linux.log 2>&1
zipname=OI-N150-GPU-RUN012-TL10-RESULTS-RU.zip
(
    cd kit
    find . -type f ! -path ./SHA256SUMS.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt
    sha256sum --quiet -c SHA256SUMS.txt
    zip -qr "../$zipname" .
)
unzip -tq "$zipname"
unzip -q "$zipname" -d clean
bash clean/restore.sh "$root/offline"
bash offline/repo/gpu-n150/run012/tl10/check.sh "$root/offline/basekit/base" "$root/verify" "$root/clean/input/inputs"
sha256sum "$zipname"
