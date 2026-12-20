#!/bin/bash
# Linux only. Unmodified Team Lead package, source to installer byte checks.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
unset PYTHONOPTIMIZE PYTHONPATH
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
kit=$(cd "$(dirname "$0")" && pwd)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
(cd "$kit";sha256sum --quiet -c SHA256SUMS)
cd "$d"
hold=AX101-RUN217-RC5-TEAMLEAD-REVIEW-HOLD.zip
echo "829ad2172b46b3792b9057e35490cf13340cfc63da005a595c47a16e401915ab  $kit/$hold" | sha256sum -c -
unzip -q "$kit/$hold" -d tl
(cd tl; sha256sum --quiet -c SHA256SUMS)
unzip -q "$kit/Sources.zip" -d src
unzip -q "$kit/AX101-RUN217-RC5-TL76-Installer.zip"
app=AX101-RUN217-Installer/app
x=src/ax101-run217
for f in "$app"/*;do
    cmp "$f" "$x/app/${f##*/}"
    cat "$f" >"$x/app/${f##*/}"
done
for f in tl/tests/* tl/0*.md tl/SHA256SUMS tl/run_review.py;do cmp "$f" "$x/review/TL50-52/${f#tl/}";done
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60.diff"
 git apply -R --whitespace=nowarn "$kit/TL57.diff"
 git apply -R --whitespace=nowarn "$kit/TL55.diff"
 git apply -R --whitespace=nowarn "$kit/TL52-verified.diff"
 git apply -R --whitespace=nowarn "$kit/TL52.diff"
 git apply -R --whitespace=nowarn "$kit/RC5-verified.diff")
p=held/ax101-run217
for f in tl/baseline-rc5/*;do cmp "$f" "$p/app/${f##*/}";done
for f in tl/reference/tests/*;do cmp "$f" "$p/tests/${f##*/}";done
diff -qr "$p/driver" "$x/driver"
diff -qr "$p/ci" "$x/ci"
cmp src/.github/workflows/ax101-run217.yml held/.github/workflows/ax101-run217.yml
echo TL52_SOURCE_PAIR=PASS
python3 -IB tl/run_review.py
python3 -IB tl/run_review.py --app "$app"
function guarded_python() {
    /usr/bin/python3 -B "$kit/loopback-only.py" "$@"
}
guarded_python "$p/review/Controls/rc4-loopback.py" "$p"
if guarded_python "$p/review/Controls/rc4-loopback.py" "$x" >empty.log 2>&1;then exit 1;fi
cat empty.log
grep -q "AssertionError: ('ok', .*'web_ok': 0,.*'primary_web_error': 'bad_http'.*'backup_web_error': 'bad_http'" empty.log
echo TL51_EMPTY_200_PAIR=PASS
for test in test_tl50 test_tl51 test_tl52 mixed52 postdrop52;do
    guarded_python "$x/tests/$test.py"
done
for i in {1..15};do
    guarded_python "$x/tests/test_tl50.py" Moves.test_async_intents Moves.test_restart_after_confirmed_drop
    echo "TL50_THREAD_REPEAT=PASS $i"
done
echo TL52_REPLAY=PASS
