"""Fail closed unless the native VM, source, harvest and offline package agree."""
import hashlib,os,re,sys,stat,zipfile
from pathlib import Path
from series import SHA,HERE,anchor,require,prev
from package.transaction import FDI,MODULES,CONF
NAME='CHUWI-LANE-B-P45-OPENINDIANA-2026.10'
DIAG='CHUWI-P45-DIAGNOSTICS'
POLICY={'install.sh','rollback.sh','uninstall.sh','README.md','INSTALL-RU.md','transaction.py','chuwipad.fdi'}
INVENTORY=POLICY|set(MODULES)|{CONF,'package-manifest.p5m','BUILD-IDENTITY.txt','verify-package.sh'}
def digest(b):
    return hashlib.sha256(b).hexdigest()

def markers(f,*expected):
    lines=f.read_text().splitlines()
    for x in expected:
        require(lines.count(x)==1,str(f)+' '+x)
        if '=' in x:
            require(sum(l.startswith(x.split('=')[0]+'=') for l in lines)==1,'ambiguous '+x)

def check_zip(z,commit,run):
    with zipfile.ZipFile(z) as f:
        names={NAME+'/'+n for n in INVENTORY|{'PACKAGE.SHA256'}}
        require(len(f.infolist())==len(names)==15 and set(f.namelist())==names,'wrong ZIP contents')
        require(not f.testzip(),'ZIP CRC')
        for i in f.infolist():
            mode=i.external_attr>>16
            require(stat.S_ISREG(mode) and (not i.filename.endswith('.sh') or mode & 0o100),i.filename)
        data={n.split('/',1)[1]:f.read(n) for n in names}
    rows=data['PACKAGE.SHA256'].decode().splitlines()
    require(len(rows)==14 and set(rows)=={digest(data[n])+'  '+n for n in INVENTORY},'package hashes')
    for n in POLICY:
        require(data[n]==(HERE/'package'/n).read_bytes(),n)
    identity=data['BUILD-IDENTITY.txt'].decode().splitlines()
    for field in ('REPOSITORY_COMMIT='+commit,'PRODUCTION_RUN_ID='+run,
         'ILLUMOS_COMMIT='+anchor.PIN,'ILLUMOS_TREE='+anchor.TREE,
         'WORKFLOW_ID=LANE-B-P45-OPENINDIANA','PATCH_SERIES_COUNT=45','PATCH_MANIFEST_SHA256='+SHA):
        require(identity.count(field)==1,field)
    for n in MODULES:
        b=data[n]
        require(b[:6]==b'\x7fELF\x02\x01' and b[18:20]==b'\x3e\x00' and b'.SUNW_ctf' in b,n)
    for symbol in [b'__dtrace_probe_chuwi__'+s for s in
                   (b'send',b'sent',b'wire',b'read',b'input',b'drop',b'pressure',b'gesture',b'delta',b'suppress',b'tap',b'pulse',b'empty')]+[
                   b'canputnext',b'mcopyout',b'mcopyin',b'i2c_client_transfer_tagged']:
        require(symbol+b'\0' in data[MODULES[-1]],symbol.decode())
    return data

def diagnostics(data,z):
    files={f.name:f.read_bytes() for f in (HERE/'diagnostics').iterdir() if f.is_file()}
    require(set(files)=={'collect.py','README-RU.txt','transport.d','route.d'},'diagnostic inventory')
    files['BUILD-IDENTITY.txt']=data['BUILD-IDENTITY.txt']
    files['installed.sha256']=''.join(digest(data[n])+'  /'+dest+'\n'
           for n,dest in [(m,m) for m in MODULES+[CONF]]+[('chuwipad.fdi',FDI)]).encode()
    files['SHA256SUMS']=''.join(digest(files[n])+'  '+n+'\n' for n in sorted(files)).encode()
    with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as f:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(DIAG+'/'+n)
            i.external_attr=0o100644<<16
            f.writestr(i,b,zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(z) as f:
        require(not f.testzip() and all(f.read(DIAG+'/'+n)==b for n,b in files.items()),'diag')

def release(log,dest,commit,run):
    require(bool(re.fullmatch('[a-f0-9]{40}',commit)) and run.isdigit(),'identity')
    h=log/'guest-harvest'
    markers(log/'post36-summary.txt','POST36_GATE=PASS','CANDIDATE='+commit,'SERIES_SHA256='+prev.SHA,
            'FAILED_COMMANDS=0','SKIP=0','NEW_TEST_COMMANDS=16')
    markers(log/'enhanced-summary.txt','ENHANCED_GATE=PASS','CANDIDATE='+commit,'SERIES_SHA256='+SHA,
            'FAILED_COMMANDS=0','SKIP=0','ENHANCED_COMMANDS=15')
    markers(log/'preflight-summary.txt','HOST_PREFLIGHT=PASS','TEST_COMMANDS=39','FAILED_COMMANDS=0')
    markers(log/'build-summary.txt','FULL_NIGHTLY_EXIT_CODE=0','FULL_NIGHTLY=PASS',
            'EXACT_TARGET_KERNEL_MODULES=PASS','ELF_CTF_DEPENDENCIES=PASS','INSTALLABLE_PACKAGE=PASS',
            'PRODUCTION_RUN_ID='+run,'kernel_commit='+anchor.PIN,'kernel_tree='+anchor.TREE)
    markers(log/'dtrace-check.txt','DTRACE_COMPILE=PASS')
    markers(log/'nightly-status.txt','FULL_NIGHTLY=PASS')
    markers(log/'git-target-identity.txt','HEAD='+anchor.PIN,'TREE='+anchor.TREE,'SHALLOW=false')
    markers(log/'package-staging-verification.stdout','PACKAGE_VERIFY=PASS','PACKAGE_FILES_VERIFIED=14',
            'TAGGED_API_ELF_LINK_VISIBILITY=PASS')
    markers(h/'harvest-summary.txt','HARVEST_RUN_ID='+run,'BUILD_SCRIPT_EXIT_CODE=0','TARGET_LOG_HARVEST=PASS')
    require((h/'target-log-file-list.txt').stat().st_size>0,'empty target log list')
    z=log/(NAME+'.zip')
    require(digest(z.read_bytes())==Path(str(z)+'.sha256').read_text().strip(),'digest')
    data=check_zip(z,commit,run)
    for n in MODULES:
        mod=Path(n).name
        require(('PARTIAL_MODULE_PRESENT='+mod) in (h/'harvest-summary.txt').read_text().splitlines(),mod)
        require(data[n]==(h/(mod+'.partial')).read_bytes()==(log/(mod+'.module')).read_bytes(),mod)
    dest.mkdir()
    (dest/z.name).write_bytes(z.read_bytes())
    diagnostics(data,dest/(DIAG+'.zip'))
    print(data['BUILD-IDENTITY.txt'].decode(),data['PACKAGE.SHA256'].decode(),sep='')
    for f in sorted(dest.iterdir()):
        require(0<f.stat().st_size<2**20,'oversize')
        print(digest(f.read_bytes()),f.name)
    print('HARVEST_AND_SMALL_ARTIFACTS=PASS')
if __name__=='__main__':
    release(Path(sys.argv[1]),Path(sys.argv[2]),os.environ['GITHUB_SHA'],os.environ['GITHUB_RUN_ID'])
