#!/bin/bash
# Paired controls on the unchanged independent tests. Isolated Linux, no radio.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
kit=$(cd "$(dirname "$0")" && pwd)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
(cd "$kit"; sha256sum --quiet -c SHA256SUMS)
cd "$d"
unzip -q "$kit/Sources.zip" -d src
x=src/ax101-run217
tl="$kit/TL39-42-review"
diff -qr "$x/review/TL39-42" "$tl"
(cd "$tl";sha256sum --quiet -c SHA256SUMS)
unzip -q "$kit/AX101-RUN217-RC5-TL60-Installer.zip"
for f in AX101-RUN217-Installer/app/*;do cmp "$f" "$x/app/${f##*/}";cat "$f" >"$x/app/${f##*/}";done
cp -a src rc4
(cd rc4;git apply -R --whitespace=nowarn "$kit/RC5.diff")
p=rc4/ax101-run217
unzip -q "$kit/Recovery/TL42/AX101-RUN217-Installer.zip" -d tl42
for f in tl42/AX101-RUN217-Installer/app/*;do cmp "$f" "$p/app/${f##*/}";done
cmp tl42/AX101-RUN217-Installer/iwx AX101-RUN217-Installer/iwx
diff -qr "$p/driver" "$x/driver"
diff -qr "$p/ci" "$x/ci"
cmp rc4/.github/workflows/ax101-run217.yml src/.github/workflows/ax101-run217.yml
for t in replay_tl43 replay_tl44;do
 args=()
 if [ "$t" = replay_tl43 ];then args=(--baseline);fi
 /usr/bin/python3 -B "$x/review/TL43-49/$t.py" "$p" "${args[@]}" |tee -a parent.log
done
if /usr/bin/python3 -B "$x/review/TL43-49/replay_tl43.py" "$p" >new.log 2>&1;then exit 1;fi
grep -Fx 'AssertionError: System DNS not tested for mixed results' new.log |tee -a parent.log
cmp parent.log "$x/evidence/rc5-original.txt"
echo TL43_ORIGINAL=PASS
for t in replay_tl43 replay_tl44;do
 /usr/bin/python3 -B "$x/review/TL43-49/$t.py" "$x"
done
/usr/bin/python3 -B "$x/review/Controls/rc5-negative.py" "$p" --baseline
/usr/bin/python3 -B "$x/review/Controls/rc5-negative.py" "$x"
/usr/bin/python3 -B "$x/review/Controls/rc5-abi.py" "$kit" "$x"
cp -a rc4 before
(cd before;git apply -R --whitespace=nowarn "$kit/parent.diff";git apply -R --whitespace=nowarn "$kit/TL42.diff")
diff -qr before/ax101-run217/driver "$x/driver"
diff -qr before/ax101-run217/ci "$x/ci"
cmp before/.github/workflows/ax101-run217.yml src/.github/workflows/ax101-run217.yml
# Verify app of the pre-fix control directly against the held CI installer.
python3 -B - "$kit" <<'PY'
from pathlib import Path
import io,sys,json,zipfile,hashlib
k=Path(sys.argv[1])
a,=[a for a in json.loads((k/'ACTIONS.json').read_text())['artifacts'] if a['name'].endswith('-Installer-for-review')]
with zipfile.ZipFile(k/'Logs.zip') as z:
    raw=z.read('ci/%s.zip'%a['id'])
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    old=z.read('AX101-RUN217-Installer.zip')
assert hashlib.sha256(old).hexdigest()=='4f5a8f716f7402652b8ed6611c5bed58b160546bd90af22b45423da961f93f19'
with zipfile.ZipFile(io.BytesIO(old)) as z:
    before=Path('before/ax101-run217/app')
    after=Path('src/ax101-run217/app')
    scope={p.name for p in Path('AX101-RUN217-Installer/app').iterdir()}
    assert len(scope)==12
    assert scope=={Path(n).name for n in z.namelist() if '/app/' in n}
    for p in before.iterdir():
        if p.name in scope:
            assert p.read_bytes()==z.read('AX101-RUN217-Installer/app/'+p.name)
        else:
            assert p.read_bytes()==(after/p.name).read_bytes()
    assert z.read('AX101-RUN217-Installer/iwx')==Path('AX101-RUN217-Installer/iwx').read_bytes()
print('TL42_IDENTICAL_NATIVE_AND_OLD_CONTROL=PASS')
PY
rc=0
bash "$tl/run-review.sh" before/ax101-run217 >negative.log 2>&1 || rc=$?
test "$rc" = 1
python3 -B - <<'PY'
import re
s=open('negative.log').read()
fails=re.findall('^FAIL: (test_\\w+)',s,re.M)
assert re.findall(r'^Ran (\d+) tests',s,re.M)==['8','5']
assert sorted(fails)==sorted('test_forget_immediate_off test_revoke_immediate_off test_toggle_on_then_off test_no_preclick_result_as_manual_success test_power_off test_switch_automatic_failure test_waiting_for_new_manual_result'.split()),fails
assert not re.search('^ERROR:',s,re.M)
print('TL42_NEGATIVE_PAIR=PASS',*fails)
PY
for i in $(seq 1 "${1:-10}");do
    bash "$tl/run-review.sh" "$x" >independent.log 2>&1 || { cat independent.log; exit 1; }
    grep -E '^Ran 8 tests' independent.log
    grep -E '^Ran 5 tests' independent.log
    test "$(grep -c '^OK$' independent.log)" = 2
    /usr/bin/python3 -B "$x/tests/tl42.py" -v 2>&1 |tee new.log
    grep -q '^Ran 33 tests' new.log
    grep -qx 'OK' new.log
    echo TL42_REPEAT=PASS "$i"
done

/usr/bin/python3 -B "$x/tests/test_rc5.py"
/usr/bin/python3 -B "$x/tests/tls217.py"
/usr/bin/python3 -B "$x/diagnostics/analysis_test.py"
/usr/bin/python3 -B "$x/review/Controls/rc4-loopback.py" "$x"
/usr/bin/python3 -B "$x/review/Controls/rc3-long.py" "$x"
/usr/bin/python3 -B "$x/review/Controls/rc3-long.py" "$x" --duplicates
echo RC5_EXTRA=PASS
