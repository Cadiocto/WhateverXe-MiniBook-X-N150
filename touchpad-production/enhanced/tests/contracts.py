"""Check generated packaging, failure gates and exact workflow. No device I/O."""
import hashlib,sys,subprocess as sp,tempfile,re,zipfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from series import SHA,anchor,P,series,digest
from release import NAME,INVENTORY,DIAG,check_zip,diagnostics,release
preview,logs=map(Path,sys.argv[1:])
wf=(P.parent/'.github/workflows/lane-b-p36.yml').read_text()
assert wf.count('vmactions/openindiana-vm@')==1 and wf.count('ref: ${{ github.sha }}')==2
assert 'cancel-in-progress: false' in wf and wf.count('persist-credentials: false')==2
assert wf.count('7b1e8f59a117ffec88b3f6c4f5c60b9c6ad29626')==2
assert wf.count('agent/simple-mouse-mvp-executor-20261216')==3
assert 'needs: qualify' in wf and "needs.qualify.result == 'success'" in wf
ordered=['TEST_COMMANDS=39','lane-b/host.sh','post36/gate.py','enhanced/gate.py','needs: qualify',
         'NEW_TEST_COMMANDS=16','enhanced/series.py replay','diff -r','lane-b/guest.ksh',
         'enhanced/release.py','path: small/'+NAME+'.zip','path: small/'+DIAG+'.zip']
assert sorted(ordered,key=wf.index)==ordered
runner=(preview/'guest.ksh').read_text()
verify=(preview/'verify-package.sh').read_text()
assert runner.index('POST36_GATE=PASS')<runner.index('ENHANCED_GATE=PASS')<runner.index('series.py" verify')<runner.index(
    'production_require_nightly_success "$nightly_rc"')<runner.index('PKGNAME=')
assert runner.count('tp_iichid.dacf')==0 and 'CHUWI-LANE-B-P36' not in runner+verify
assert 'PATCH_SERIES_COUNT=45' in runner and 'PATCH_SERIES_COUNT=45' in verify
_,rows=series()
for r in rows[24:]:
    line='PATCH_%04d_SHA256=%s'%(r.number,r.sha256)
    assert line in runner and line in verify
parts=verify.split('# The current runtime kernel')
assert len(parts)==2
v=parts[0].replace('/usr/bin/digest -a sha256 "$file"',"""sha256sum "$file" | cut -d' ' -f1""")
identity=runner.split('<<IDENTITY\n')[1].split('\nIDENTITY')[0]
identity=identity.replace('${GITHUB_SHA:-unknown}','a'*40).replace('${GITHUB_RUN_ID:-unknown}','42')+'\n'
names=re.search('expected_files="(.*)"',verify)[1].split()
assert set(names)==INVENTORY and len(names)==14
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    f=root/NAME; f.mkdir()
    def pkg(i,entries):
        for name in names:
            file=f/name;file.parent.mkdir(exist_ok=True,parents=True)
            file.write_text(i if name=='BUILD-IDENTITY.txt' else v if name=='verify-package.sh' else 'host-test-only')
        (f/'PACKAGE.SHA256').write_text(''.join(digest(f/n)+'  '+n+'\n' for n in entries))
    def test(ok):
        rc=sp.run(['sh',f/'verify-package.sh']).returncode
        assert (rc==0)==ok
    pkg(identity,names);test(True)
    for bad in [identity.replace('COUNT=45','COUNT=36'),identity.replace(SHA,'0'*64),
                identity+'PRODUCTION_RUN_ID=99\n',identity.replace(rows[-1].sha256,'0'*64)]:
        pkg(bad,names);test(False)
    pkg(identity,names[:-1]+names[:1]);test(False)
    pkg(identity,names);(f/'extra').touch();test(False)
    (f/'extra').unlink();(f/'README.md').unlink();(f/'README.md').symlink_to('INSTALL-RU.md');test(False)
    (f/'README.md').unlink();pkg(identity,names);(f/'transaction.py').write_text('changed');test(False)
    def reject(fn):
        try:fn()
        except (SystemExit,FileNotFoundError):return
        raise AssertionError('unsafe package or evidence accepted')
    reject(lambda:release(root,root/'out','a'*40,'42'))
    assert not (root/'out').exists()
    z=root/'incomplete.zip'
    with zipfile.ZipFile(z,'w') as archive:archive.write(f/'install.sh','install.sh')
    reject(lambda:check_zip(z,'a'*40,'42'))
    diagnostics({n:(f/n).read_bytes() for n in names},root/'test.zip')
print('PASS workflow guards, package identity/inventory, digest/duplicate/link mutations, missing harvest and incomplete ZIP')
