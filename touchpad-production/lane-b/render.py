"""Generate isolated guest files only. No shell installer or build is run."""
from pathlib import Path
import shutil
import subprocess
import sys
from candidate import BASE, SHA, P, require, series, digest

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=False)
_, patches = series()
driver = 'usr/src/uts/intel/tp_iichid'
shutil.copytree(P/'driver',out/driver)
for patch in patches[33:]:
    subprocess.run(['git','apply','--include='+driver+'/*',patch.path],cwd=out,check=True,
        env={**__import__('os').environ,'GIT_CEILING_DIRECTORIES':str(out.parent)})
for path in (P/'lane-b/result.sha256').read_text().splitlines():
    h,name=path.split()
    if name.startswith(driver+'/'):
        require(digest(out/name)==h, 'driver overlay '+name)

def replace(s,a,b):
    require(s.count(a)==1,'template anchor '+a)
    return s.replace(a,b)

def identity(s):
    return s.replace('BUILD68-CANDIDATE-OPENINDIANA','LANE-B-P36-OPENINDIANA').replace(
        'PATCH_SERIES_COUNT=31','PATCH_SERIES_COUNT=36').replace(BASE,SHA)

extra=[f'PATCH_{p.number:04d}_SHA256={p.sha256}' for p in patches[31:]]
runner=identity((P/'build/run-production-build.ksh').read_text())
runner=replace(runner,'set -eu\n\nLOGDIR=', '''set -eu

DERIVED="$GITHUB_WORKSPACE/touchpad-production-logs/lane-b"
LOGDIR=''')
runner=runner.replace('0001-0031','0001-0036').replace('0001..0031','0001..0036')
runner=replace(runner,'SOURCE_ARCHIVE=', '''for mark in HOST_PREFLIGHT=PASS TEST_COMMANDS=39 FAILED_COMMANDS=0; do
    grep -Fxq "$mark" "$LOGDIR/preflight-summary.txt" || exit 1
done
grep -Fxq LANE_B_HOST_CHECKS=PASS "$LOGDIR/lane-b-host.log" || exit 1
SOURCE_ARCHIVE=''')
runner=replace(runner,'PKGNAME=', '''production_require_nightly_success "$nightly_rc" || exit 1
PKGNAME=''')
runner=replace(runner,'-eq 31','-eq 36')
runner=replace(runner,'"$PRODUCTION_ROOT/build/apply-patch-series.py" validate "$PRODUCTION_ROOT"',
    '"$PRODUCTION_ROOT/lane-b/candidate.py" verify "$TARGET" "$PATCH_LOG"')
runner=replace(runner,'    echo "PATCH_MANIFEST_RESULT=PASS"', ''.join(
    '    echo "'+e+'"\n' for e in extra)+'    echo "PATCH_MANIFEST_RESULT=PASS"')
runner=replace(runner,'\nPATCH_MANIFEST_SHA256=', '\n'+'\n'.join(extra)+'\nPATCH_MANIFEST_SHA256=')
runner=runner.replace('$PRODUCTION_ROOT/build/fix-illumos-kernel-compile.py','$DERIVED/compat.py')
runner=runner.replace('$PRODUCTION_ROOT/driver','$DERIVED/'+driver).replace(
    '$GITHUB_WORKSPACE/touchpad-production/driver','$DERIVED/'+driver)
for name in ['verify-package.sh','install.sh','rollback.sh']:
    runner=replace(runner,'$GITHUB_WORKSPACE/touchpad-production/package/'+name,'$DERIVED/'+name)
runner=runner.replace('CHUWI-TOUCHPAD-PRODUCTION-OPENINDIANA','CHUWI-LANE-B-P36-OPENINDIANA')
require('PATCH_SERIES_COUNT=31' not in runner and '0031.txt' not in runner and
        'BUILD68' not in runner and 'candidate.py" verify' in runner,'legacy runner')
(out/'guest.ksh').write_text(runner)
compat=(P/'build/fix-illumos-kernel-compile.py').read_text()
compat=replace(compat,'"ddi_get_time()" in tp','"uniqtime32(&event.time)" in tp')
(out/'compat.py').write_text(compat)

verify=identity((P/'package/verify-package.sh').read_text())
verify=replace(verify,'# Verify every packaged file', ''.join(
    f"""grep -Fqx '{e}' "$IDENTITY" || fail "wrong {e[:10]}"\n""" for e in extra)+
    """awk -F= 'NF != 2 || seen[$1]++ {exit 1}' "$IDENTITY" || fail "duplicate identity"
# Verify every packaged file""")
expected=' '.join(sorted(['BUILD-IDENTITY.txt','INSTALL-RU.md','README.md','install.sh',
    'kernel/drv/amd64/i2cnex','kernel/drv/amd64/intel_lpss_i2c','kernel/drv/amd64/tp_iichid',
    'kernel/drv/intel_lpss_i2c.conf','package-manifest.p5m','rollback.sh','tp_iichid.dacf',
    'uninstall.sh','verify-package.sh']))
verify=replace(verify,'count=0',f'''expected_files="{expected}"
actual_files=$(LC_ALL=C awk '{{print $2}}' "$MANIFEST" | LC_ALL=C sort | paste -sd ' ' -)
[ "$actual_files" = "$expected_files" ] || fail "package inventory mismatch"
count=0''')
verify=replace(verify,'[ "$count" -ge 10 ]','[ "$count" -eq 13 ]')
(out/'verify-package.sh').write_text(verify)
# Complete the backup before installing even the first module.
paths='kernel/drv/amd64/i2cnex kernel/drv/amd64/intel_lpss_i2c kernel/drv/amd64/tp_iichid kernel/drv/intel_lpss_i2c.conf etc/dacf.conf'
install=(P/'package/install.sh').read_text()
install=replace(install,'    copy_or_mark_absent "$rel"\n','')
install=replace(install,'copy_or_mark_absent etc/dacf.conf\n','')
install=replace(install,'    cp -p "$PKGDIR/$rel" "/$rel"', '''    cp "$PKGDIR/$rel" "/$rel"
    chown root:sys "/$rel"
    case "$rel" in
        *.conf) chmod 0644 "/$rel" ;;
        *) chmod 0755 "/$rel" ;;
    esac''')
install=replace(install,'trap rollback_on_error 0',f'''for rel in {paths}; do
    copy_or_mark_absent "$rel"
done
trap rollback_on_error 0''')
install=replace(install,'trap - 0 HUP INT TERM\nprintf', 'printf')
install=replace(install,'echo "Installed driver','trap - 0 HUP INT TERM\necho "Installed driver')
(out/'install.sh').write_text(install)
rollback=(P/'package/rollback.sh').read_text()
rollback=replace(rollback,'if [ -f "$BACKUP/added-tp_iichid" ]; then', '''for rel in '''+paths+'''; do
    if [ -f "$BACKUP/$rel.present" ]; then
        [ -f "$BACKUP/$rel" ] && [ ! -e "$BACKUP/$rel.absent" ] || exit 1
    else
        [ -f "$BACKUP/$rel.absent" ] || exit 1
    fi
done
if [ -f "$BACKUP/added-tp_iichid" ]; then''')
(out/'rollback.sh').write_text(rollback)
for script in out.glob('*.sh'):
    subprocess.run(['sh','-n',script],check=True)
subprocess.run(['bash','-n',out/'guest.ksh'],check=True)
print('HOST_RENDER_ONLY=PASS')
