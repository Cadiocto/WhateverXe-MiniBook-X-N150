#!/bin/bash
# Keep the expected HOLD and both independent applications in separate processes.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
unset PYTHONOPTIMIZE PYTHONPATH
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
kit=$(cd "$(dirname "$0")" && pwd)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
(cd "$kit";sha256sum --quiet -c SHA256SUMS)
cd "$d"
hold=AX101-RUN217-RC5-TL52-TEAMLEAD-REVIEW-HOLD.zip
echo "69893aa77dbd341817634ce5e1119dfbc4f1300a4e458b339ae6db4d3c7c69cc  $kit/$hold" | sha256sum -c -
unzip -q "$kit/$hold" -d tl
(cd tl; test "$(wc -l <SHA256SUMS)" -eq 73;sha256sum --quiet -c SHA256SUMS)
cmp tl/reference/AX101-RUN217-RC5-TEAMLEAD-REVIEW-HOLD.zip "$kit/AX101-RUN217-RC5-TEAMLEAD-REVIEW-HOLD.zip"
unzip -q "$kit/Sources.zip" -d src
unzip -q "$kit/AX101-RUN217-RC5-TL74-Installer.zip"
app=AX101-RUN217-Installer/app
x=src/ax101-run217
for f in tl/tests/* tl/0*.md tl/SHA256SUMS tl/run_review.py tl/PROMPT.txt;do
    cmp "$f" "$x/review/TL53-55/${f#tl/}"
done
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$kit/TL74-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60.diff"
 git apply -R --whitespace=nowarn "$kit/TL57.diff"
 git apply -R --whitespace=nowarn "$kit/TL55.diff"
 git apply -R --whitespace=nowarn "$kit/TL52-verified.diff")
p=held/ax101-run217
for f in tl/baseline-1.4.11/*;do cmp "$f" "$p/app/${f##*/}";done
for f in tl/reference/tests/*;do cmp "$f" "$p/tests/${f##*/}";done
diff -qr "$p/driver" "$x/driver"
diff -qr "$p/ci" "$x/ci"
cmp src/.github/workflows/ax101-run217.yml held/.github/workflows/ax101-run217.yml
echo TL55_SOURCE_PAIR=PASS
python3 -IB tl/run_review.py |tee negative.log
if python3 -IB tl/run_review.py --app "$p/app" >red.log 2>&1;then exit 1;else test $? -eq 1;fi
cat red.log
grep -qx 'CANDIDATE=HOLD' red.log
grep '^RESULT ' negative.log|tail -1|cmp - <(grep '^RESULT ' red.log)
echo STRICT_RED=PASS
python3 -IB tl/run_review.py --app "$x/app"
echo SOURCE55=PASS
for f in "$app"/*;do cmp "$f" "$x/app/${f##*/}";done
python3 -IB tl/run_review.py --app "$app"
echo INSTALLER55=PASS
for f in "$app"/*;do cat "$f" >"$x/app/${f##*/}";done
function guarded_python() {
    /usr/bin/python3 -B "$kit/loopback-only.py" "$@"
}
# Confirm all five additional failures against the pre-fix application.
cp -a src before_edges
(cd before_edges;git apply -R --whitespace=nowarn "$kit/TL74-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60.diff"
 git apply -R --whitespace=nowarn "$kit/TL57.diff"
 git apply -R --whitespace=nowarn "$kit/TL55-edges.diff")
cp "$x/tests/test_tl55_edges.py" before_edges/ax101-run217/tests/
if guarded_python before_edges/ax101-run217/tests/test_tl55_edges.py >edges.log 2>&1;then exit 1;else test $? -eq 1;fi
cat edges.log
grep -qx 'FAILED (failures=5)' edges.log
echo EDGES_RED=PASS
for test in test_tl53 test_tl53_paths test_tl54 test_tl55 test_tl55_edges process55 mixed55;do
    guarded_python "$x/tests/$test.py"
done
for i in {1..12}; do
    guarded_python "$x/tests/test_tl53.py" Replace.test_real_queue
    python3 -IB tl/tests/replay.py "$app" --case TL53_worker_submit
    echo "TL55_REPEAT=PASS $i"
done
echo TL55_REPLAY=PASS
