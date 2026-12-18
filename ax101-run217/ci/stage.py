"""Adapt only the verified build scripts in the ephemeral AX101 runner workspace."""
from pathlib import Path
import hashlib,json,sys
import os
if "GITHUB_RUN_ID" in os.environ:
    print("AX101_CI",os.environ["GITHUB_RUN_ID"],"attempt",os.environ["GITHUB_RUN_ATTEMPT"],"head",os.environ["GITHUB_SHA"],flush=True)
def boot_retry(builder):
    # The pinned builder retries the first login, but fails outright on a
    # postBuild reboot timeout. Use the same serial restart once, strictly
    # before any guest build command. Require the exact audited input.
    path=builder/'build.py'
    raw=path.read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    if sha!='fe13b984c2aa99d93516f2178d71cad27665baeaf9395338bd58876460b477a8':
        raise ValueError('unexpected VM bootstrap source')
    before=b'        if not _wait_ssh():'
    after=b'        if not _wait_ssh(max_retries=36, restart_cb=_restart):'
    if raw.count(before)!=1:
        raise ValueError('postBuild check not unique')
    updated=raw.replace(before,after)
    compile(updated,str(path),'exec')
    path.write_bytes(updated)
    print('BOOTSTRAP_PIN_SHA256='+sha)
    print('BOOTSTRAP_OVERLAY_SHA256='+hashlib.sha256(updated).hexdigest())
    print('POSTBOOT_SSH_RETRY=PASS')

if sys.argv[1:2]==['--boot-retry']:
    boot_retry(Path(sys.argv[2]))
    sys.exit(0)

D=Path(__file__).resolve().parent
r=Path(sys.argv[1])
scripts=r/'run106-support'
pins=json.loads((D/'support.json').read_text())
for name,h in pins.items():
    if hashlib.sha256((scripts/name).read_bytes()).hexdigest()!=h:
        raise SystemExit('unexpected support revision '+name)
for name in ['prepare-builder.sh','native-build.sh','package-run106.py']:
    path=scripts/name
    s=path.read_text().replace('ax101-run106-rx-ownership-validation','agent/ax101-run217-full-wifi')
    def insert(old,new):
        global s
        assert s.count(old)==1,old
        s=s.replace(old,new)
    if name=='prepare-builder.sh':
        insert('cat > "$STAGING/BUILD-IDENTITY.txt"', '''cp -a "$REPO_ROOT/ax101-run217" "$STAGING/ax101-run217"
cp -a "$REPO_ROOT/ax101-run216" "$STAGING/ax101-run216"
# Transfer only verified Git objects, shallow boundary and tree id.
# No checkout files, hooks, remotes or host configuration cross this boundary.
cp -a "$REPO_ROOT/upstream216/.git/objects" "$STAGING/solnix-objects"
cp "$REPO_ROOT/upstream216/.git/shallow" "$STAGING/solnix-shallow"
cp "$ARTIFACTS/solnix-tree.txt" "$STAGING/solnix-tree.txt"
cp "$REPO_ROOT/old216/payload/iwx-so-a0-hr-b0-77" "$STAGING/firmware77"
cp "$REPO_ROOT/old216/LICENSE.iwlwifi_firmware" "$STAGING/firmware77.license"
cat > "$STAGING/BUILD-IDENTITY.txt"''')
        insert('source_repository=', 'run217_base=9736c0c4a3353559dce46621dfbc54497444048f\nrun217_parent_driver=4e4c47d493c8103fc84bb3bcb5973c586d044774\nrun216_parent=c8d410a71b3d706372f5fe3e1d5534757786ebd3\nsource_repository=')
    if name=='native-build.sh':
        insert('git clone --no-checkout https://github.com/atiq-cs/solnix.git "$SRC"',
               """git init -q "$SRC"
git -C "$SRC" remote add origin https://github.com/atiq-cs/solnix.git
cp -R /tmp/run106-inputs/solnix-objects/. "$SRC/.git/objects/"
cp /tmp/run106-inputs/solnix-shallow "$SRC/.git/shallow"
git -C "$SRC" fsck --full --no-reflogs "$PIN"
test "$(git -C "$SRC" rev-parse "$PIN^{tree}")" = "$(cat /tmp/run106-inputs/solnix-tree.txt)"
git -C "$SRC" rev-parse "$PIN^{tree}" > "$ART/solnix-tree.txt" """.rstrip())
        # RUN87 static checks run unmodified before applying the final delta.
        insert('ax101_diag_pass RUN87_SOURCE_STATIC','''ax101_diag_pass RUN87_SOURCE_STATIC
X=/tmp/run106-inputs/ax101-run216
cp "$ART/run106-generated-iwx-source.c" "$ART/baseline-215.c"
cp "$ART/run106-canonical-if_iwx.illumos.patch" "$ART/baseline-215.patch"
test "$(digest -a sha256 "$ART/baseline-215.c" | awk '{print $1}')" = 5bce689400fe8ffe52e2ef97f2554254169e623674c6020ed8e01c0eb4467641
test "$(digest -a sha256 "$ART/baseline-215.patch" | awk '{print $1}')" = 08450d479a2b3ff0c931190c0d8420b9ebb07cb62715f1b7fa30d915b975ff96
python3 "$X/driver/apply.py" "$SRC" 2>&1 | tee "$ART/run216-replay.log"
Y=/tmp/run106-inputs/ax101-run217
python3 "$Y/driver/apply.py" "$SRC" 2>&1 | tee "$ART/run217-replay.log"
grep -Fx 'RUN217_TWO_GENERATIONS=PASS' "$ART/run217-replay.log"
python3 -B "$Y/tests/tl14.py" "$SRC" 2>&1 | tee -a "$ART/run217-replay.log"
python3 -B "$Y/tests/tl23_radio.py" "$SRC" 2>&1 | tee -a "$ART/run217-replay.log"
python3 -B "$Y/tests/rc4_sta.py" "$SRC" 2>&1 | tee -a "$ART/run217-replay.log"
python3 -B "$Y/tests/rc3_join.py" "$SRC" 2>&1 | tee -a "$ART/run217-replay.log"
python3 -B "$Y/tests/rc2_radio.py" "$SRC" 2>&1 | tee -a "$ART/run217-replay.log"
grep -Fx 'TL14_LIFECYCLE=PASS' "$ART/run217-replay.log"
cd "$SRC/src/ports/wifi/iwx"
cp build/if_iwx_illumos.c "$ART/run106-generated-iwx-source.c"
cp build/dev/pci/if_iwxvar.h "$ART/run106-generated-iwxvar.h"
cp patches/if_iwx.illumos.patch "$ART/run106-canonical-if_iwx.illumos.patch"
cp patches/if_iwxvar.illumos.patch "$ART/run106-canonical-if_iwxvar.illumos.patch"
for f in run106-generated-iwx-source.c run106-generated-iwxvar.h run106-canonical-if_iwx.illumos.patch run106-canonical-if_iwxvar.illumos.patch; do
  digest -a sha256 "$ART/$f" > "$ART/$f.sha256"
done
# Keep both historical and filename-based sidecars in agreement.
for f in run106-generated-iwx-source.c run106-generated-iwxvar.h; do
  cp "$ART/$f.sha256" "$ART/${f%.*}.sha256"
done
cp iwx_glue.c ../iwm/iwm_gld.c "$ART/"
/usr/sbin/svccfg validate "$X/app/ax101.xml"
python3 -B - "$X" <<'PYCHECK' | tee "$ART/run216-native-python.log"
import sys,ctypes
from pathlib import Path
for p in Path(sys.argv[1]).rglob('*.py'):
    compile(p.read_bytes(),str(p),'exec')
lib=ctypes.CDLL("libdladm.so.1")
for f in ('dladm_open','dladm_close','dladm_name2info','dladm_set_linkprop'):
    getattr(lib,f)
print('NATIVE_SYNTAX_SMFFILE_LIBDLADM=PASS')
# Read-only guest verification. Never install a service or initiate a join.
import os,tempfile
sys.path.insert(0,str(Path(sys.argv[1])/'app'))
import telemetry,controller,storage,priv,axio
import importlib.util,stat
spec=importlib.util.spec_from_file_location('setup216',Path(sys.argv[1])/'install/setup.py')
setup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
for name in ('/var/adm','/var/opt'):
    print('GUEST_DIR_MODE',name,oct(stat.S_IMODE(Path(name).stat().st_mode)))
assert os.uname().version=='illumos-c893fd03ad'
assert telemetry.SYSTEM==Path('/')/setup.LOG
for name in (setup.LOG,setup.DB,setup.LIB,setup.MOD,setup.FW,setup.HELP,setup.MAN,'usr/bin/ax101-report'):
    path=Path('/')/name
    setup.secure(path if name in (setup.DB,setup.LOG,setup.LIB) else path.parent)
print('GUEST_INSTALL_PATHS=PASS')
with tempfile.TemporaryDirectory() as temp:
    dest=Path(temp)/'transaction'
    before=setup.item(b'RUN215',0o600,os.getuid(),os.getgid())
    after=setup.item(b'RUN216',0o600,os.getuid(),os.getgid())
    for version in (before,after,before,None):
        setup.replace(dest,version)
        assert setup.capture(dest)==version
    print('GUEST_FILE_RESTORE=PASS')
handle=ctypes.c_void_p()
lib.dladm_open.argtypes=[ctypes.POINTER(ctypes.c_void_p)]
lib.dladm_close.argtypes=[ctypes.c_void_p]
lib.dladm_close.restype=None
assert lib.dladm_open(ctypes.byref(handle))==0
lib.dladm_close(handle)
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    os.umask(0o077)
    profiles=storage.Profiles(root)
    assert profiles.all()=={}
    j=telemetry.Journal(root/'.local/share/ax101-216')
    j('start')
    q=telemetry.report(root)
    data=q.read_text()
    assert q.stat().st_mode & 0o777==0o600 and 'tray=1 rejected=0' in data
    assert 'PROBES not requested' in data and 'VERSIONS / SHA256' in data
    print('GUEST_REPORT_OFFLINE=PASS')
    assert axio.V=='1.4.2'
    source=root/'messages'
    source.write_text('Dec 16 01:02:03 iwx0: ax216 alive attempt=5 err=11 irq=0'+chr(10))
    for _ in range(2):
        cursor=telemetry.Cursor(j)
        cursor.emit(cursor.read(source))
        assert cursor.path.exists()
        cursor.close()
    records,bad=telemetry.history(j.dir,os.getuid(),0o600)
    assert not bad and sum(r['event']=='kernel' for r in records)==1
    print('GUEST_CURSOR_REOPEN=PASS')
    print('GUEST_COMMAND_CODES',axio.snapshot()['rcs'])
    print('BOOT_SOURCE_PRESENT',bool(j.epoch))
print('GUEST_LIBDLADM_OPEN_CLOSE=PASS')
# Run the synthetic integration contracts again under the target interpreter.
# Tests only use temporary files and in-memory network responses.
import subprocess
x=Path(sys.argv[1])
for suite,extra in [('tl_review_tests.py',[str(x)]),('test_rc2.py',[])]:
    subprocess.run([sys.executable,'-B',str(x/'tests'/suite)]+extra,
                   stderr=subprocess.STDOUT,check=True)
print('GUEST_RC2_CONTRACTS=PASS')
for suite,extra in [('tl_late_connection.py',[str(x)]),('test_rc3.py',[])]:
    subprocess.run([sys.executable,'-B',str(x/'tests'/suite)]+extra,
                   stderr=subprocess.STDOUT,check=True)
print('GUEST_RC3_CONTRACTS=PASS')
PYCHECK
python3 -B "$Y/ci/guest217.py" 2>&1 | tee "$ART/run217-native-python.log"
grep -Fx 'OI_RUN217_PYTHON=PASS' "$ART/run217-native-python.log"''')
        insert('FWBASE="https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git/plain"\ncurl -fL "$FWBASE/iwlwifi-so-a0-hr-b0-77.ucode?id=20241017" -o "$ART/iwx-so-a0-hr-b0-77"\ncurl -fL "$FWBASE/LICENCE.iwlwifi_firmware?id=20241017" -o "$ART/iwx-license"',
               'cp /tmp/run106-inputs/firmware77 "$ART/iwx-so-a0-hr-b0-77"\ncp /tmp/run106-inputs/firmware77.license "$ART/iwx-license"')
        insert('cp iwx "$ART/iwx"', """cp iwx "$ART/iwx"
AX217_SHA=$(sed -n 's/^source_commit=//p' "$ART/BUILD-IDENTITY.txt")
AX217_RUN=$(sed -n 's/^run_id=//p' "$ART/BUILD-IDENTITY.txt")
python3 -B "$Y/ci/guest_transaction.py" "$ART/iwx" "$AX217_SHA" "$AX217_RUN" > "$ART/run217-transaction.log" 2>&1 || {
    cat "$ART/run217-transaction.log"
    exit 1
}
cat "$ART/run217-transaction.log"
grep -q '^OI_RUN217_TRANSACTION=PASS' "$ART/run217-transaction.log"
""")
        insert('BUILD_OK: exact R5 integration source replayed;', 'BUILD_OK: exact R5 integration + RUN216 replayed;')
    path.write_text(s)
