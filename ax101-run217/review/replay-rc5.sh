#!/usr/bin/env bash
# Execute from a *verified* review kit on Linux, unprivileged. No laptop or network.
set -Eeuo pipefail
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
K=$(cd "$(dirname "$0")" && pwd)
cd "$K"
mode=${1:-full}
case "$mode" in full|local|package|tl14|evidence) ;; *) exit 2;; esac
sha256sum --quiet -c SHA256SUMS
R="$K/Recovery"
D=$(mktemp -d)
trap 'rm -rf -- "$D"' EXIT
cd "$D"
mkdir release
cp "$K"/{Sources.zip,BUILD.txt,driver.patch} release/
cp "$K/AX101-RUN217-RC5-TL76-Installer.zip" release/AX101-RUN217-Installer.zip
cp "$K/INSTALL.txt" release/INSTALL-RUN217.txt
echo "bccdca14aa471db9e20437c687fca08c1ba60f99e46c6bbd4e0c743cca8f4da5  $R/TL42/AX101-RUN217-Installer.zip" |sha256sum -c -
unzip -q "$R/TL42/AX101-RUN217-Installer.zip" -d tl42
unzip -q release/Sources.zip -d project
unzip -q "$K/illumos-subset.zip"
unzip -q "$R/AX101-OpenIndiana-Hipster-2026.10-RUN215-Complete-Release.zip" '*/*.original.zip'
p=AX101-OpenIndiana-Hipster-2026.10-RUN215-Complete-Release
driver="$p/01_DRIVER/AX101-OpenIndiana-RUN106-OFFLINE.original.zip"
echo "cc0ba42a280050861005e8afd9f564940ff84e2252a21881513c7de4cb77a7b8  $driver" |sha256sum -c -
unzip -q "$driver" -d old216
unzip -q "$p"/02_APPLICATION/*original.zip
unzip -q "$R/AX101-RUN216-RC3-Complete-Release.zip" '*/AX101-RUN216-RC3-Installer.zip'
unzip -q AX101-RUN216-RC3-Complete-Release/AX101-RUN216-RC3-Installer.zip
unzip -q "$R/AX101-TL13.zip"
echo "763b1f758fb891d51c1e2e9de5c9365f6da68a36f0723259ce7614e6d0b7f7cb  $R/TL14/AX101-RUN217-Installer.zip" | sha256sum -c -
unzip -q "$R/TL14/AX101-RUN217-Installer.zip" -d tl14
echo "ac5e76e78594e3460d492101b4d17cf913e6e259d28d768db28228417b7a234f  $R/RC2/AX101-RUN217-Installer.zip" | sha256sum -c -
unzip -q "$R/RC2/AX101-RUN217-Installer.zip" -d rc2
echo "c0e3189bbe26b5b032b22936f4490b4b0e1dfc084fac44feb57dd53cf8ba1d8b  $R/TL31/AX101-RUN217-Installer.zip" |sha256sum -c -
unzip -q "$R/TL31/AX101-RUN217-Installer.zip" -d tl31
unzip -q "$R"/AX101-Diagnostics-RUN215-D1-verified.zip
X="$D/project/ax101-run217"
H="$D/headers/usr/src"
cmp "$X/driver/run217.patch" release/driver.patch
if [ "$mode" != package ] && [ "$mode" != evidence ];then
 cp -a project base42
 (cd base42;git apply -R --whitespace=nowarn "$K/RC5.diff";git apply -R --whitespace=nowarn "$K/parent.diff")
 for f in tl42/AX101-RUN217-Installer/app/*;do cmp "$f" "base42/ax101-run217/app/${f##*/}";done
 cat project/r5-integration-transfer/parts/part-*.b64|base64 -d >bundle.zip
 echo 'a716503cc1a4fcf42004f459584492144739ea7aa12563e6fa1af5d2bc4dab0a  bundle.zip' |sha256sum -c -
 unzip -q bundle.zip -d r5
 for f in project/r5-integration-transfer/ci-overlays/000[1-4]-*.patch;do
   patch -s --batch --forward --fuzz=0 -p1 -d r5 < "$f"
 done
 if [ "$mode" = tl14 ]; then
   bash "$K/Controls/negative5.sh" "$K" tl14
   exit 0
 fi
 for v in 216 217;do
   bash "project/ax101-run$v/ci/qualify.sh" r5 project/wifi-ax101 old216 "$H" project/ax101-run216
 done
 python3 -B "$X/tests/wlan_layout.py" "$H/lib/libdladm/common/libdlwlan.h"
 python3 -B "$X/tests/tl13-illumos.py" "$X/update" "$H/cmd/profiles/profiles.c"
 python3 -B "$X/tests/rc3-negative.py" project/ax101-run216
 python3 -B "$K/check-abi.py" "$X" "$H"
 bash "$K/Controls/negative5.sh" "$K"
 echo REPLAY_LOCAL=PASS
fi
if [ "$mode" = local ];then exit 0;fi
app=$(sed -n "s/^commit=//p" release/BUILD.txt)
sha=$(sed -n "s/^driver=//p" release/BUILD.txt)
run=$(sed -n "s/^run=//p" release/BUILD.txt)
unzip -q "$K/Logs.zip" 'ci/*' -d records
python3 -B - "$sha" "$run" <<'PY'
import hashlib,zipfile,json,pathlib,sys
root=pathlib.Path('records/ci')
j=json.loads((root/'actions.json').read_text())
assert len(j['artifacts'])==4 and j['jobs'][0]['conclusion']=='success'
assert str(j['run_id'])==sys.argv[2] and j['jobs'][0]['run_id']==j['run_id']
for a in j['artifacts']:
    assert a['workflow_run']['head_sha']==sys.argv[1]
    assert a['workflow_run']['id']==j['run_id']
    assert a['workflow_run']['head_branch']=='agent/ax101-run217-full-wifi'
    f=root/(str(a['id'])+'.zip')
    assert a['digest']=='sha256:'+hashlib.sha256(f.read_bytes()).hexdigest()
    with zipfile.ZipFile(f) as z:
        assert z.testzip() is None
        z.extractall('verified/'+a['name'])
PY
V=verified/AX101-RUN217
tar --no-same-owner -xzf "$V-Evidence/guest-artifacts.tar.gz"
python3 -B - "$X" <<'PY'
import pathlib,hashlib,sys,json
x=pathlib.Path(sys.argv[1])
spec=json.loads((x/'driver/source.json').read_text())
files=spec['after']
assert hashlib.sha256((x/'driver/run217.patch').read_bytes()).hexdigest()==spec['patch']
guest=pathlib.Path('ax101-run106-artifacts')
log=(guest/'run217-replay.log').read_text().splitlines()
# apply.py checks before, after git apply, after --update and after both regenerations.
for phase,repeats in [('before',1),('after',4)]:
    rows=[line for line in log if line.startswith(phase+' ')]
    assert rows==[phase+' '+name+' '+sha for name,sha in spec[phase].items()]*repeats
for name,sha in files.items():
    for suffix,f in [('if_iwx_illumos.c','run106-generated-iwx-source.c'),('if_iwxvar.h','run106-generated-iwxvar.h')]:
        if name.endswith(suffix):
            assert hashlib.sha256((guest/f).read_bytes()).hexdigest()==sha
print('GUEST_SOURCE_MATCH=PASS')
PY
python3 -B "$X/ci/verify.py" ax101-run106-artifacts old216 check "$sha" "$run"
(cd "$V-Module" && sha256sum --quiet -c SHA256SUMS)
cmp check/iwx "$V-Module/iwx"
test "$app" != "$sha"
test "$sha" = e0ea34923388e30d878f81ea5b9d85fd8ee96e3c
test "$run" = 50342435105
echo "0e1b2377b6f879d9b167319c8378ce6592ece95c999a1285cc2b88946be11c79  check/iwx" |sha256sum -c -
echo "4f5a8f716f7402652b8ed6611c5bed58b160546bd90af22b45423da961f93f19  $V-Installer-for-review/AX101-RUN217-Installer.zip" |sha256sum -c -
unzip -p "$V-Installer-for-review/AX101-RUN217-Installer.zip" AX101-RUN217-Installer/iwx |cmp - check/iwx
mkdir changed
cp check/{iwx,SHA256SUMS} changed/
printf "." >>changed/iwx
for variant in module driver run oldrun;do
 args=(check/iwx "$sha" "$run")
 case $variant in
   module) args[0]=changed/iwx;;
   driver) args[1]=b27ccf28252da47834a0bb10434ce411d12c20ac;;
   run) args[2]=0;;
   oldrun) args[2]=50238632072;;
 esac
 if python3 -B "$X/package.py" reject "$app" "${args[@]}" >reject.log 2>&1;then exit 1;fi
 grep -Eq '^ValueError: (RC5 requires current driver and matching provenance|unverified module)' reject.log
 test ! -f reject/AX101-RUN217-Installer.zip
 echo REJECT_WRONG_${variant}=PASS
done
for out in local1 local2;do
 python3 -B "$X/package.py" "$out" "$app" check/iwx "$sha" "$run"
 for file in AX101-RUN217-Installer.zip INSTALL-RUN217.txt;do
   cmp "$out/$file" "release/$file"
   ! cmp -s "$out/$file" "$V-Installer-for-review/$file" || exit 1
 done
done
unzip -q release/AX101-RUN217-Installer.zip -d release
pkg="$D/release/AX101-RUN217-Installer"
(cd "$pkg" && sha256sum --quiet -c SHA256SUMS)
cmp "$pkg/iwx" check/iwx
for f in "$pkg"/app/*;do cmp "$f" "$X/app/${f##*/}";cat "$f" >"$X/app/${f##*/}";done
echo RC5_BOTH_REPACKS_MATCH=PASS
(cd "$K"; python3 -B Controls/rc5-package.py)
bash "$K/Controls/guest-check.sh" "$X" "$D/ax101-run106-artifacts"
echo REPLAY_EVIDENCE=PASS
if [ "$mode" = evidence ];then exit 0;fi
bash "$K/package-tests.sh" "$X" "$D/project/ax101-run216" "$D/AX101-RUN216-RC3-Installer" "$D/AX101-TL13" "$D/release"
python3 -B "$X/tests/tl13-illumos.py" "$pkg" "$H/cmd/profiles/profiles.c"
bash "$X/tests/box217.sh" release
TMPDIR=/dev/shm python3 -B "$X/tests/transaction217.py" "$D/ax101-wifi-tray-pkg" "$D/AX101-Diagnostics-RUN215" "$D/old216" "$D/AX101-RUN216-RC3-Installer" "$D/AX101-TL13" "$pkg" "$D/tl14/AX101-RUN217-Installer" "$D/rc2/AX101-RUN217-Installer" "$D/tl31/AX101-RUN217-Installer" "$D/tl42/AX101-RUN217-Installer"
unzip -q "$R/TL62/AX101-RUN217-RC5-TL62-Installer.zip" -d tl62
TMPDIR=/dev/shm python3 -B "$X/tests/migration64.py" "$D/ax101-wifi-tray-pkg" "$D/AX101-Diagnostics-RUN215" "$D/old216" "$D/AX101-RUN216-RC3-Installer" "$D/AX101-TL13" "$pkg" "$D/tl14/AX101-RUN217-Installer" "$D/rc2/AX101-RUN217-Installer" "$D/tl31/AX101-RUN217-Installer" "$D/tl42/AX101-RUN217-Installer" 1.4.15 "$D/tl62/AX101-RUN217-Installer"
unzip -q "$R/TL66/AX101-RUN217-RC5-TL66-Installer.zip" -d tl66
TMPDIR=/dev/shm python3 -B "$X/tests/migration64.py" "$D/ax101-wifi-tray-pkg" "$D/AX101-Diagnostics-RUN215" "$D/old216" "$D/AX101-RUN216-RC3-Installer" "$D/AX101-TL13" "$pkg" "$D/tl14/AX101-RUN217-Installer" "$D/rc2/AX101-RUN217-Installer" "$D/tl31/AX101-RUN217-Installer" "$D/tl42/AX101-RUN217-Installer" 1.4.17 "$D/tl66/AX101-RUN217-Installer"
unzip -q "$R/TL72/AX101-RUN217-RC5-TL72-Installer.zip" -d tl72
TMPDIR=/dev/shm python3 -B "$X/tests/migration64.py" "$D/ax101-wifi-tray-pkg" "$D/AX101-Diagnostics-RUN215" "$D/old216" "$D/AX101-RUN216-RC3-Installer" "$D/AX101-TL13" "$pkg" "$D/tl14/AX101-RUN217-Installer" "$D/rc2/AX101-RUN217-Installer" "$D/tl31/AX101-RUN217-Installer" "$D/tl42/AX101-RUN217-Installer" 1.4.19 "$D/tl72/AX101-RUN217-Installer"
unzip -q "$R/TL74/AX101-RUN217-RC5-TL74-Installer.zip" -d tl74
TMPDIR=/dev/shm python3 -B "$X/tests/migration64.py" "$D/ax101-wifi-tray-pkg" "$D/AX101-Diagnostics-RUN215" "$D/old216" "$D/AX101-RUN216-RC3-Installer" "$D/AX101-TL13" "$pkg" "$D/tl14/AX101-RUN217-Installer" "$D/rc2/AX101-RUN217-Installer" "$D/tl31/AX101-RUN217-Installer" "$D/tl42/AX101-RUN217-Installer" 1.4.20 "$D/tl74/AX101-RUN217-Installer"
echo REPLAY_PACKAGE=PASS
