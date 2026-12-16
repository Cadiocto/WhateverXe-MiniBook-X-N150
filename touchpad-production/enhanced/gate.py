"""Run in the P40-qualified worktree; all failures are fatal."""
import os,subprocess as sp,sys,resource,shlex
from pathlib import Path
from series import LOG,HERE,P,DRIVER,SHA
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
os.chdir(HERE)
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ.pop('PYTHONOPTIMIZE',None)
target,logs=map(lambda s:Path(s).resolve(),sys.argv[1:3])
preview=logs/'p45-preview'
proof=logs/'enhanced'
proof.mkdir(exist_ok=True)
summary=logs/'enhanced-summary.txt'
summary.write_text('ENHANCED_GATE=INCOMPLETE\n')
lane=P/'lane-b'
py=['python3','-B']
source=Path(sys.argv[3]).resolve()
cmds=[
    ['bash','tests/compile.sh',target,'baseline'],
    py+['series.py','extend' if len(sys.argv)==4 else 'verify',target,logs/LOG],
    py+['series.py','verify',target,logs/LOG],
    ['bash','tests/compile.sh',target,'gestures'],
    ['bash','tests/compile.sh',target,'xorg',source],
    ['bash','tests/install.sh'],
    py+['tests/check_diag.py',logs/'reads-check.d'],
    ['bash',lane/'hid.sh',target,target],
    py+[lane/'lifecycle.py',target],
    ['bash','tests/previous.sh',target],
    ['bash',lane/'syntax.sh',target,*sorted((target/DRIVER).glob('*.c')),
        target/'usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c'],
    py+['render.py',preview],
    py+[preview/'compat.py',target,preview/DRIVER,logs/'p45-compat.txt'],
    py+['tests/contracts.py',preview,logs],
    ['bash','tests/compile.sh',target,'tap'],
]
assert len(cmds)==15
if len(sys.argv)>4:
    assert sys.argv[4]=='recheck'
    from series import prev
    prev.inventory(Path(sys.argv[5]))
    cmds[0][2]=sys.argv[5]
for i,cmd in enumerate(cmds,1):
    label=proof/('%02d'%i)
    title=shlex.join(list(map(str,cmd)))
    print(i,title,flush=True)
    label.with_suffix('.cmd').write_text(title+'\n')
    with label.with_suffix('.stdout').open('wb') as out,label.with_suffix('.stderr').open('wb') as err:
        try: rc=sp.run(cmd,stdout=out,stderr=err,timeout=420).returncode
        except sp.TimeoutExpired: rc=124
    label.with_suffix('.exit').write_text(str(rc)+'\n')
    if rc!=0:
        for ext in ('.stdout','.stderr'):
            print(label.with_suffix(ext).read_text(errors='replace')[-3500:])
        raise SystemExit('FAIL '+title)
    print('PASS',i)
summary.write_text('ENHANCED_GATE=PASS\nENHANCED_COMMANDS=%d\nFAILED_COMMANDS=0\nSKIP=0\nCANDIDATE=%s\nSERIES_SHA256=%s\n'%(
    len(cmds),os.environ.get('GITHUB_SHA','LOCAL_UNPUBLISHED'),SHA))
print(summary.read_text())
