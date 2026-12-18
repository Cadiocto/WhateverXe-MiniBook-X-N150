#!/bin/bash
# Non-root Linux. Extract only a verified review copy. Optional argument is a matching Git checkout.
set -euo pipefail
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH
package=$(cd "$(dirname "$0")" && pwd)
checkout=
if [ "$#" -gt 0 ];then checkout=$(realpath "$1");fi
(cd "$package" && sha256sum --quiet -c SHA256SUMS)

root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
cd "$root"
unzip -q "$package"/AX101-RUN217-Complete-Release.zip
sha256sum --quiet -c SHA256SUMS
unzip -q Diagnostics.zip -d diag
(cd diag; for s in test217 test_resume test_rc2 test_tl22 test_stability test_tl31 test_rc4 tls217 analysis_test;do python3 -B tests/$s.py || exit 1;done)
unzip -q Sources.zip -d src
for f in diag/app/*;do cmp "$f" "src/ax101-run217/app/${f##*/}";done
cmp INSTALL-RUN217-RC4-TL42.txt "$package"/INSTALL-RUN217-RC4-TL42.txt
cmp ROLLBACK-RUN217-RC4-TL42.txt "$package"/ROLLBACK-RUN217-RC4-TL42.txt
cmp RUN217-STATE.md "$package"/RUN217-STATE.md
echo DIAGNOSTICS_MATCH=PASS
(cd src;find ax101-run217/{app,driver,update,ci,tests} -type f -print0 | sort -z | xargs -0 sha256sum >../frozen)
cd src
if test -s "$package"/state.diff; then git apply --whitespace=nowarn "$package"/state.diff; fi
cmp RUN217-STATE.md "$package"/RUN217-STATE.md
if [ -n "$checkout" ];then diff -qr ax101-run217 "$checkout/ax101-run217" -x __pycache__;fi
sha256sum --quiet -c ../frozen
for f in check-abi.py replay-tl42.sh gui-tests.sh replay.sh package-tests.sh verify-handoff.py verify-offline.sh Controls/{guest-check.sh,negative.sh,rc4-bgqueue.py,rc4-phases.py,rc4-package.py};do
    cmp "$package/$f" "ax101-run217/review/$f"
done
for f in ax101-run217/review/TL42-*-RU.md;do
    base=${f##*/TL42-}
    cmp "$f" "$package/$base"
    cmp "$f" "../$base"
done
echo STATE_APPLY=PASS
cmp ../diag/analyze217.py ax101-run217/diagnostics/analyze217.py
cmp "$package/Controls/rc3-long.py" ax101-run217/review/Controls/rc3-long.py
python3 -B "$package/Controls/rc3-long.py" ax101-run217
python3 -B "$package/Controls/rc3-long.py" ax101-run217 --duplicates
echo POST_BUILD_DIAGNOSTICS_MATCH=PASS
cmp "$package/Controls/rc4-loopback.py" ax101-run217/review/Controls/rc4-loopback.py
python3 -B "$package/Controls/rc4-loopback.py" ax101-run217
cmp "$package/Controls/guest-check.sh" ax101-run217/review/Controls/guest-check.sh
unzip -q "$package/Logs.zip" 'ci/*' -d "$root/artifacts"
python3 - "$package/ACTIONS.json" "$root/artifacts/ci" "$root/artifacts" <<'PY'
from pathlib import Path
import json,sys,zipfile
f,d,out=map(Path,sys.argv[1:])
a,=[a for a in json.loads(f.read_text())['artifacts'] if a['name'].endswith('-Evidence')]
with zipfile.ZipFile(d/(str(a['id'])+'.zip')) as z:
    z.extract('guest-artifacts.tar.gz',out)
PY
tar xzf "$root/artifacts/guest-artifacts.tar.gz" --no-same-owner -C "$root/artifacts"
bash "$package/Controls/guest-check.sh" ax101-run217 "$root/artifacts/ax101-run106-artifacts"
echo RC4_OFFLINE=PASS
