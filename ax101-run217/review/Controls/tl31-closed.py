"""Read-only final receipt. Run with both verified handoffs next to a clone named project."""
from pathlib import Path
import json,sys,hashlib,subprocess
from io import BytesIO
from zipfile import ZipFile
from collections import Counter
fn=Path("AX101-RUN217-RC3-TL31-TEAMLEAD-HANDOFF.zip")
k=ZipFile(fn)
def archive(z,n):return ZipFile(BytesIO(z.read(n)))
def git(*args):return subprocess.check_output(['git','-C','project',*args])
def sha(b):return hashlib.sha256(b).hexdigest()
r=archive(k,'AX101-RUN217-Complete-Release.zip')
a=json.loads(k.read('APPLICATION.json'))
ref=a['source']
check=a['checkpoint']
assert git('rev-parse',ref+':ax101-run217').decode().strip()==a['source_tree']
assert git('merge-base','--is-ancestor',check,'origin/agent/ax101-run217-full-wifi')==b''
assert git('show',check+':RUN217-STATE.md')==k.read('RUN217-STATE.md')
assert git('show',check+':ax101-run217/review/TL31-REPORT-RU.md')==k.read('REPORT-RU.md')
assert git('diff','--binary','--full-index',ref,check)==k.read('state.diff')
assert git('diff','--binary','--full-index',a['driver_source'],ref)==k.read('TL31.diff')
assert not git('diff',a['driver_source'],ref,'--','ax101-run217/driver','.github/workflows/ax101-run217.yml','ax101-run217/ci/BUILD')
assert git('show',check+':ax101-run217/review/Controls/tl31-package.py')==k.read('Controls/tl31-package.py')
assert k.read('TL31-review/profile-check.py')==git('show',ref+':ax101-run217/tests/profile-check.py')
assert a['sources_zip']==sha(r.read('Sources.zip'))
old=ZipFile('AX101-RUN217-RC3-TEAMLEAD-HANDOFF.zip')
for n in old.namelist():
 if n.startswith('Recovery/'):assert old.read(n)==k.read(n)
held=archive(old,'AX101-RUN217-Complete-Release.zip')
zipname='AX101-RUN217-Installer.zip'
pkg=archive(r,zipname)
module='AX101-RUN217-Installer/iwx'
assert archive(held,zipname).read(module)==pkg.read(module)
assert held.read('driver.patch')==r.read('driver.patch')
assert held.read('ROLLBACK-RUN217.txt')==r.read('ROLLBACK-RUN217.txt')
assert sha(held.read(zipname))==a['held_installer']
logs=archive(k,'Logs.zip')
prior=archive(old,'Logs.zip')
for n in prior.namelist():
 if n!='README-RU.md':assert prior.read(n)==logs.read(n),n
assert not any(f.endswith(('.pyc','.jpeg','.jpg')) for f in k.namelist())
pics=archive(k,'Screenshots.zip')
assert len(pics.namelist())==86
assert sum(f.endswith('217-tl31-profiles.png') for f in pics.namelist())==4
print('GIT_SOURCE_AND_CHECKPOINT=PASS',ref,check)
print('PREVIOUS_LOGS_UNCHANGED=PASS',len(prior.namelist())-1)
print('RECOVERY_UNCHANGED=PASS',sum(n.startswith('Recovery/') for n in k.namelist()))
print('NATIVE_IWX_EQUAL_TO_HELD_RELEASE=PASS',sha(pkg.read(module)))
print('ROLLBACK_COMMAND_EQUAL=PASS')
print('SCREENSHOTS=PASS',len(pics.namelist()))
print('NEW_INSTALLER',sha(r.read(zipname)))
print('HANDOFF',fn.stat().st_size,sha(fn.read_bytes()))
