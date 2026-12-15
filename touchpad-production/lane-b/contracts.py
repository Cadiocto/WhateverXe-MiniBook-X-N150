"""Non-native gates, rollback sandbox and package identity negative controls."""
from pathlib import Path
import tempfile, subprocess, sys, shutil, hashlib, re, os, shlex
from candidate import HERE, P, SHA, NAME, series, require, digest, files

t, log = map(Path,sys.argv[1:])
derived=log/'lane-b'
helper, rows=series()
wf=HERE/'workflow.yml.in'
runner=(derived/'guest.ksh').read_text()
verify=(derived/'verify-package.sh').read_text()
manifest=P/'patches'/NAME
source=wf.read_text()

def run(cmd,ok=True,**kw):
    r=subprocess.run(cmd,capture_output=True,text=True,**kw)
    print(shlex.join(map(str,cmd)),r.returncode,r.stdout,r.stderr)
    require((r.returncode==0)==ok,'unexpected result')

run(['ruby','-ryaml','-e',"""s=YAML.load_file(ARGV[0]); abort unless s[true].keys==['workflow_dispatch'] && s['jobs'].keys==['lane-b']""",wf])
require('fetch-depth: 0' not in source and 'git fetch' not in source and
    'agent/simple-mouse-mvp-executor-20261216' in source and
    'b6ee33fab3b2460a8101ac59ed7df073df20a7d6' in source and
    source.index('TEST_COMMANDS=39')<source.index('lane-b/host.sh')<source.index('tar --numeric-owner')<source.index('lane-b/guest.ksh'),'workflow')
require('candidate.py" verify' in runner and runner.index('candidate.py" verify')<runner.index('PKGNAME=') and
    'PATCH_SERIES_COUNT=31' not in runner and '0031.txt' not in runner,'guest')
for r in rows[24:]:
    line=f'PATCH_{r.number:04d}_SHA256={r.sha256}'
    require(line in runner and line in verify,line)
for marker in ('WORKFLOW_ID=LANE-B-P36-OPENINDIANA','PATCH_SERIES_COUNT=36','PATCH_MANIFEST_SHA256='+SHA):
    require(marker in verify and marker in runner,marker)
require(runner.index('HOST_PREFLIGHT=PASS') < runner.index('LANE_B_HOST_CHECKS=PASS') < runner.index('SOURCE_ARCHIVE=') and
        runner.index('production_require_nightly_success "$nightly_rc"') < runner.index('PKGNAME=') and
        'fetch --no-tags https://github.com/illumos/illumos-gate.git c893fd03ad8b8be59f62b9f3a1573835ff5b1b67' in source,'strict prerequisites')
print('PASS workflow, guest guard and package identity')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    # Mutations only affect this temporary copy.
    patches=root/'patches'
    shutil.copytree(P/'patches',patches)
    m=patches/NAME
    original=m.read_text().splitlines(True)
    for mutation in (original[:-1],original[:-2]+original[-2:][::-1],original+[original[-1]]):
        m.write_text(''.join(mutation))
        try:helper.load_series(root)
        except SystemExit as exc:print('PASS rejected',exc)
        else:raise SystemExit('bad series accepted')
    m.write_bytes(manifest.read_bytes())
    (patches/rows[-1].filename).write_bytes(b'changed')
    try:helper.load_series(root)
    except SystemExit as exc:print('PASS rejected',exc)
    else:raise SystemExit('bad hash accepted')
    # Run only the portable pre-ELF verifier with SHA-256 replacing Solaris digest.
    v=verify.split('# The current runtime kernel')[0]
    v=v.replace('/usr/bin/digest -a sha256 "$file"',"""sha256sum "$file" | cut -d' ' -f1""")
    identity=runner.split('<<IDENTITY\n')[1].split('\nIDENTITY')[0]
    identity=identity.replace('${GITHUB_SHA:-unknown}','a'*40).replace('${GITHUB_RUN_ID:-unknown}','42')+'\n'
    fixture=root/'fixture'
    expected=re.search('expected_files="(.*)"',verify)[1].split()
    def pkg(i,entries):
        for name in expected:
            file=fixture/name;file.parent.mkdir(exist_ok=True,parents=True)
            file.write_text(i if name=='BUILD-IDENTITY.txt' else v if name=='verify-package.sh' else 'host-test-only')
        (fixture/'PACKAGE.SHA256').write_text(''.join(digest(fixture/n)+'  '+n+'\n' for n in entries))
    cmd=['sh',fixture/'verify-package.sh']
    pkg(identity,expected);run(cmd)
    for bad in (identity.replace('COUNT=36','COUNT=31'),identity+'PATCH_SERIES_COUNT=31\n',identity.replace(SHA,'0'*64)):
        pkg(bad,expected);run(cmd,False)
    pkg(identity,expected[:-1]+expected[:1]);run(cmd,False)
    print('PASS synthetic inventory and identity mutations')
    # Exercise rollback logic against an isolated mock filesystem with no driver registration.
    disk=root/'disk';backup=root/'backup'
    script=(derived/'rollback.sh').read_text()
    script=script.replace('/usr/sbin/rem_drv','false').replace('"/$(dirname','"'+str(disk)+'/$(dirname').replace('"/$rel"','"'+str(disk)+'/$rel"')
    require('"/$rel"' not in script and '/usr/sbin/' not in script,'sandbox')
    (root/'rollback-test').write_text(script)
    paths=[s for s in expected if s.startswith('kernel/')]+['etc/dacf.conf']
    for i,name in enumerate(paths):
        file=disk/name; file.parent.mkdir(parents=True,exist_ok=True);file.write_text('new')
        old=backup/name;old.parent.mkdir(parents=True,exist_ok=True);old.write_text('old')
        Path(str(old)+('.present' if i%2==0 else '.absent')).touch()
    cmd=['sh',root/'rollback-test',backup]
    last=backup/paths[-1];last.unlink();run(cmd,False)
    require(all((disk/n).read_text()=='new' for n in paths),'rollback mutated before precheck')
    last.write_text('old');run(cmd)
    require(all((disk/n).read_text()=='old' if i%2==0 else not (disk/n).exists() for i,n in enumerate(paths)),'rollback')
    print('PASS mock rollback present, absent and incomplete')
    # Fail on missing final patch even if the replay log claims success.
    (root/'patches'/rows[-1].filename).write_bytes(rows[-1].path.read_bytes())
    for line in (HERE/'result.sha256').read_text().splitlines():
        _,n=line.split();(root/n).parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(t/n,root/n)
    last=root/'usr/src/uts/intel/tp_iichid/tp_iichid.c'
    last.write_bytes(last.read_bytes()+b'\n')
    from candidate import inventory
    try:inventory(root)
    except SystemExit as exc:print("PASS modified driver rejected",exc)
    else:raise SystemExit("source mutation accepted")

    installer=(derived/'install.sh').read_text()
    chunk=installer.split('install_one() {')[1].split('\n}')[0]
    require('chown root:sys "/$rel"' in chunk,'owner')
    chunk=chunk.replace('chown root:sys','true').replace('"/$(dirname','"'+str(disk)+'/$(dirname').replace('"/$rel"','"'+str(disk)+'/$rel"')
    require('"/$rel"' not in chunk and 'chown' not in chunk,'mode sandbox')
    (root/'mode-test').write_text('set -eu\nPKGDIR=$2\n'+chunk)
    for name in paths[:-1]:
        (fixture/name).chmod(0o777)
        (disk/name).touch()
        (disk/name).chmod(0o777)
        run(['sh',root/'mode-test',name,fixture])
        mode=(disk/name).stat().st_mode & 0o777
        require(mode==(0o644 if name.endswith('.conf') else 0o755),'mode '+name)
    print('PASS 0777 mode correction (mock owner)')
