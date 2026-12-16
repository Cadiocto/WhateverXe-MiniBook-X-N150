"""Build a P40 guest script from the verified P36 template, with exact anchors."""
import os, shutil, subprocess as sp, sys
from pathlib import Path
from series import P,HERE,DRIVER,SHA,series,inventory,anchor,require,digest

out=Path(sys.argv[1]).resolve()
sp.run([sys.executable,'-B',P/'lane-b/render.py',out],check=True)
_,rows=series()
for patch in rows[36:]:
    sp.run(['git','apply','--include='+str(DRIVER)+'/*',patch.path],check=True,cwd=out,
           env={**os.environ,'GIT_CEILING_DIRECTORIES':str(out.parent)})
inventory(out,True)

def sub(s,old,new):
    require(s.count(old)==1,'template '+old)
    return s.replace(old,new)

def update(s):
    return s.replace('LANE-B-P36','LANE-B-P40').replace('PATCH_SERIES_COUNT=36',
        'PATCH_SERIES_COUNT=40').replace('0001-0036','0001-0040').replace(
        '0001..0036','0001..0040').replace(anchor.SHA,SHA)

runner=update((out/'guest.ksh').read_text())
runner=sub(runner,'-eq 36','-eq 40')
runner=sub(runner,'$PRODUCTION_ROOT/lane-b/candidate.py','$PRODUCTION_ROOT/post36/series.py')
runner=sub(runner,'SOURCE_ARCHIVE=', '''grep -Fxq POST36_GATE=PASS "$LOGDIR/post36-summary.txt" || exit 1
grep -Fxq "CANDIDATE=$GITHUB_SHA" "$LOGDIR/post36-summary.txt" || exit 1
SOURCE_ARCHIVE=''')
a=runner.index('test "$(grep -Fxc',runner.index('DACF='))
b=runner.index('test -s "$TARGET/usr/src/uts/intel/intel_lpss',a)
runner=runner[:a]+'''test -s "$DACF"
if grep -Fq 'tp_iichid:' "$DACF"; then exit 1; fi
grep -Fq 'ddi_create_minor_node(dip, "chuwipad",' "$DRIVER/tp_iichid.c"
'''+runner[b:]
extra=['PATCH_%04d_SHA256=%s'%(r.number,r.sha256) for r in rows[36:]]
runner=sub(runner,'    echo "PATCH_MANIFEST_RESULT=PASS"', ''.join(
    '    echo "'+e+'"\n' for e in extra)+'    echo "PATCH_MANIFEST_RESULT=PASS"')
runner=sub(runner,'\nPATCH_MANIFEST_SHA256=','\n'+'\n'.join(extra)+'\nPATCH_MANIFEST_SHA256=')
runner=sub(runner,'cp "$GITHUB_WORKSPACE/touchpad-production/package/tp_iichid.dacf" "$PKGROOT/tp_iichid.dacf"',
    '''cp "$DERIVED/chuwipad.fdi" "$PKGROOT/chuwipad.fdi"
cp "$DERIVED/transaction.py" "$PKGROOT/transaction.py"''')
for rel in ['package/uninstall.sh','README.md','package/INSTALL-RU.md']:
    runner=sub(runner,'$GITHUB_WORKSPACE/touchpad-production/'+rel,'$DERIVED/'+Path(rel).name)
for f in (HERE/'package').iterdir():
    if f.is_file():shutil.copyfile(f,out/f.name)
files=['BUILD-IDENTITY.txt','README.md','INSTALL-RU.md','install.sh','rollback.sh',
       'uninstall.sh','verify-package.sh','transaction.py','chuwipad.fdi','package-manifest.p5m',
       'kernel/drv/intel_lpss_i2c.conf']+['kernel/drv/amd64/'+x for x in ('intel_lpss_i2c','i2cnex','tp_iichid')]
verify=update((out/'verify-package.sh').read_text())
verify=sub(verify,'# Verify every packaged file',''.join(
    "grep -Fqx '"+e+"' \"$IDENTITY\" || fail 'wrong patch hash'\n" for e in extra)+
    '# Verify every packaged file')
a=verify.index('expected_files=')
b=verify.index('actual_files=',a)
verify=verify[:a]+'expected_files="'+' '.join(sorted(files))+'"\n'+verify[b:]
verify=sub(verify,'-eq 13','-eq 14')
a=verify.index('[ -s "$ROOT/tp_iichid.dacf"')
b=verify.index('[ -s "$ROOT/package-manifest',a)
verify=verify[:a]+'''for sym in __dtrace_probe_chuwi__send __dtrace_probe_chuwi__pressure canputnext mcopyin mcopyout; do
    grep -Fq "$sym" "$VERIFY_TMP/tp_iichid.symbols" || fail "missing $sym"
done
''' + verify[b:]
for f in sorted((HERE/'package').iterdir()):
    if f.is_file():
        verify+='[ "$(/usr/bin/digest -a sha256 "$ROOT/'+f.name+'")" = "'+digest(f)+'" ] || fail "policy '+f.name+'"\n'
verify=sub(verify,'echo "PACKAGE_VERIFY=PASS"\n','')+'echo "PACKAGE_VERIFY=PASS"\n'
verify=sub(verify,'count=0','''[ ! -L "$MANIFEST" ] || fail 'linked manifest'
[ -z "$(find "$ROOT" -type l -print)" ] || fail 'linked package path'
[ "$(find "$ROOT" -type f -print | wc -l)" -eq 15 ] || fail 'extra package file'
count=0''')
require('LANE-B-P36' not in runner+verify and '0036.txt' not in runner,'legacy reference')
(out/'guest.ksh').write_text(runner)
(out/'verify-package.sh').write_text(verify)
for f in out.glob('*.sh'):
    sp.run(['sh','-n',f],check=True)
sp.run(['bash','-n',out/'guest.ksh'],check=True)
print('P40_RENDER=PASS')
