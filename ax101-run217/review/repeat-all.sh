#!/bin/bash
# Linux amd64 only. Run outside the owner's system as an ordinary user.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
unset PYTHONOPTIMIZE PYTHONPATH
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
kit=$(cd "$(dirname "$0")" && pwd)
base=$(realpath -m "${1:?pass a new output directory outside this kit}")
case "$base/" in "$kit/"*) echo 'Keep results outside the review tree' >&2; exit 2;; esac
mkdir -m 700 "$base"
printf "REVIEW_OUTPUT=%s\n" "$base"
(cd "$kit";sha256sum --quiet -c SHA256SUMS)
function all_replays() (
set -euo pipefail
d=$(realpath "$1")
base=$(realpath "$2")
mkdir -p "$base"
cd "$d"
python3 -B verify-rc5.py |tee "$base/verify.log"
export PYTHONDONTWRITEBYTECODE=1
export LC_ALL=C.UTF-8
run_replay() {
    local tag=$1
    shift
    "$@" >"$base/$tag.log" 2>&1 || { echo "FAILED $tag"; tail -14 "$base/$tag.log"; return 1; }
    echo "PASS $tag"
}
run_replay local bash replay-rc5.sh local & a=$!
run_replay package bash replay-rc5.sh package & b=$!
run_replay extra bash extra-rc5.sh 10 & c=$!
run_replay tl52 bash replay-tl52.sh & f=$!
run_replay tl55 bash replay-tl55.sh & g=$!
run_replay tl57 bash replay-tl57.sh "$base/tl57" & h=$!
run_replay tl60 bash replay-tl60.sh "$base/tl60" & j=$!
run_replay tl62 bash replay-tl62.sh "$base/tl62" & z=$!
run_replay tl64 bash replay-tl64.sh "$base/tl64" & y=$!
run_replay tl66 bash replay-tl66.sh "$base/tl66" & zz=$!
run_replay tl72 bash replay-tl72.sh "$base/tl72" & tr72=$!
unzip -q Sources.zip -d "$base/source"
run_replay gui env AX62_KIT="$d" bash "$base/source/ax101-run217/review/gui-rc5.sh" "$base/shots" & e=$!
r=0
for p in "$a" "$b" "$c" "$e" "$f" "$g" "$h" "$j" "$z" "$y" "$zz" "$tr72";do wait "$p" || r=1;done
exit "$r"
)
function repack() (
set -eu
k=$(realpath "$1")
base=$(realpath "$2")
root="$base/source"
cp -a "$root" "$base/base"
(cd "$base/base"; git apply -R --whitespace=nowarn "$k/RC5.diff")
cp -a "$base/base" "$base/again"
(cd "$base/again"; git apply --whitespace=nowarn "$k/RC5.diff")
diff -qr "$root" "$base/again"
(cd "$base/base"; git apply -R --whitespace=nowarn "$k/parent.diff")
echo PATCH_BOTH_DIRECTIONS=PASS
unzip -q "$k/Logs.zip" 'native/*' -d "$base/evidence"
(cd "$base/evidence/native"; sha256sum --quiet -c SHA256SUMS)
python3 -B "$root/ax101-run217/package.py" "$base/repack" $(sed -n "s/^commit=//p" "$k/BUILD.txt") "$base/evidence/native/iwx" e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
cmp "$base/repack/AX101-RUN217-Installer.zip" "$k/AX101-RUN217-RC5-TL72-Installer.zip"
cmp "$base/repack/INSTALL-RUN217.txt" "$k/INSTALL.txt"
echo MANUAL_REPACK=PASS
)
all_replays "$kit" "$base"
bash "$kit/replay-tl70.sh" "$base/tl70" 2>&1 |tee "$base/tl70.log"
python3 -B "$kit/validate-rc5.py" "$base"|tee "$base/validation.log"
python3 -B "$kit/process-tl52.py" "$base/source/ax101-run217" |tee "$base/process.log"
grep -q '^PROCESS52=PASS' "$base/process.log"
repack "$kit" "$base" |tee "$base/patch.log"
bash "$kit/paired-rc5.sh" "$kit" >"$base/pair.log" 2>&1
test "$(grep -c ^PAIRED_TIMING=PASS "$base/pair.log")" = 2
bash "$kit/guard-rc5.sh" "$kit" "$base/source" >"$base/guard.log" 2>&1
grep ^GUARDED_PARENT_PROCESSES=PASS "$base/guard.log"
python3 -B "$kit/verify-rc5.py"
python3 -IB "$kit/methods.py" "$base" >"$base/METHODS.tsv"
python3 -IB "$kit/matrix.py" "$base" "$base/Matrix"
if test -f "$kit/METHODS.tsv"; then cmp "$kit/METHODS.tsv" "$base/METHODS.tsv"; diff -qr "$kit/Matrix" "$base/Matrix";fi
echo ALL_REPLAYS_TL72=PASS
