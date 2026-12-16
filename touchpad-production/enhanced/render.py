"""Build a P45 guest script from the verified P40 template, with exact anchors."""
import os, shutil, subprocess as sp, sys
from pathlib import Path
from series import P,HERE,DRIVER,SHA,series,inventory,prev,require,digest

out=Path(sys.argv[1]).resolve()
sp.run([sys.executable,'-B',P/'post36/render.py',out],check=True)
_,rows=series()
for patch in rows[40:]:
    sp.run(['git','apply','--include='+str(DRIVER)+'/*',patch.path],check=True,cwd=out,
           env={**os.environ,'GIT_CEILING_DIRECTORIES':str(out.parent)})
inventory(out,True)

def sub(s,old,new):
    require(s.count(old)==1,'template '+old)
    return s.replace(old,new)

def update(s):
    return s.replace('LANE-B-P40','LANE-B-P45').replace('PATCH_SERIES_COUNT=40',
        'PATCH_SERIES_COUNT=45').replace('0001-0040','0001-0045').replace(
        '0001..0040','0001..0045').replace(prev.SHA,SHA)

runner=update((out/'guest.ksh').read_text())
runner=sub(runner,'-eq 40','-eq 45')
runner=sub(runner,'$PRODUCTION_ROOT/post36/series.py','$PRODUCTION_ROOT/enhanced/series.py')
runner=sub(runner,'SOURCE_ARCHIVE=', '''grep -Fxq ENHANCED_GATE=PASS "$LOGDIR/enhanced-summary.txt" || exit 1
grep -Fxq "CANDIDATE=$GITHUB_SHA" "$LOGDIR/enhanced-summary.txt" || exit 1
SOURCE_ARCHIVE=''')
extra=['PATCH_%04d_SHA256=%s'%(r.number,r.sha256) for r in rows[40:]]
runner=sub(runner,'    echo "PATCH_MANIFEST_RESULT=PASS"', ''.join(
    '    echo "'+e+'"\n' for e in extra)+'    echo "PATCH_MANIFEST_RESULT=PASS"')
runner=sub(runner,'\nPATCH_MANIFEST_SHA256=','\n'+'\n'.join(extra)+'\nPATCH_MANIFEST_SHA256=')
for f in (HERE/'package').iterdir():
    if f.is_file():shutil.copyfile(f,out/f.name)
files=['BUILD-IDENTITY.txt','README.md','INSTALL-RU.md','install.sh','rollback.sh',
       'uninstall.sh','verify-package.sh','transaction.py','chuwipad.fdi','package-manifest.p5m',
       'kernel/drv/intel_lpss_i2c.conf']+['kernel/drv/amd64/'+x for x in ('intel_lpss_i2c','i2cnex','tp_iichid')]
verify=update((out/'verify-package.sh').read_text())
verify=sub(verify,'# Verify every packaged file',''.join(
    "grep -Fqx '"+e+"' \"$IDENTITY\" || fail 'wrong patch hash'\n" for e in extra)+
    '# Verify every packaged file')
verify=sub(verify,'__dtrace_probe_chuwi__send ', '__dtrace_probe_chuwi__tap __dtrace_probe_chuwi__pulse __dtrace_probe_chuwi__empty __dtrace_probe_chuwi__gesture __dtrace_probe_chuwi__delta __dtrace_probe_chuwi__suppress __dtrace_probe_chuwi__send ')
for f in sorted((HERE/'package').iterdir()):
    if f.is_file():
        verify=sub(verify,digest(P/'post36/package'/f.name),digest(f))
require('LANE-B-P40' not in runner+verify and '0040.txt' not in runner,'legacy reference')
(out/'guest.ksh').write_text(runner)
(out/'verify-package.sh').write_text(verify)
for f in out.glob('*.sh'):
    sp.run(['sh','-n',f],check=True)
sp.run(['bash','-n',out/'guest.ksh'],check=True)
print('P45_RENDER=PASS')
