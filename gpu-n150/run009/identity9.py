"""Read-only inventory. Endpoints of the comparison never imply runtime ABI equality."""
from pathlib import Path
import hashlib,json,os,platform,re,shlex,subprocess as sp,sys
from contract import require,GPU
import ips
PACKAGES=(ips.AUX[0],*ips.TARGET)
TARGETS={n:r['package'] for n,r in json.loads(
    (GPU/'evidence/run005/packages.json').read_text())['files'].items()}
TARGETS['usr/include/sys/param.h']='system/header'


def answer(text):
    """Return no raw lines, paths, local account names, or unfiltered diagnostics."""
    versions={}
    outcomes={}
    current=[]
    for line in text.splitlines():
        m=re.fullmatch(r'(\S+) rc=(\d+)',line)
        if not m:
            current.append(line)
            continue
        name,code=m.groups()
        require(name in PACKAGES and name not in outcomes,'response order or duplicate')
        raw='\n'.join(current)
        current=[]
        value=ips.package(raw,name)
        if code=='0':
            require(value and raw.count('pkg://')==1,'missing or ambiguous FMRI')
            versions[name]=value
        else:
            require(not value,'inconsistent status')
        outcomes[name]=int(code)
    require(set(outcomes)==set(PACKAGES) and not any(l.strip() for l in current),'incomplete reply')
    previous=json.loads((GPU/'evidence/run008/ips.json').read_text())['records']
    origin=versions.get(PACKAGES[0])==previous[PACKAGES[0]]['snapshot']
    branches={v.split('-',1)[1].split(':')[0] for v in versions.values()}
    return dict(versions=versions,returns=outcomes,same_incorporation=origin,
                four_complete=len(versions)==4,mixed_branches=len(branches)>1,
                vm_matches=sorted(n for n,v in versions.items() if v==previous[n]['guest']),
                active_kernel_binding='UNVERIFIED',runtime_abi='UNVERIFIED')


def signature(blob):
    # This is a supplemental comparison of non-comment text only.
    text=blob.decode('ascii')
    tokens=re.sub(r'(/\*.*?\*/|//[^\n]*)', ' ',text,flags=re.S)
    tokens='\n'.join(' '.join(s.split()) for s in tokens.splitlines() if s.strip())
    return dict(sha256=hashlib.sha256(blob).hexdigest(),
                noncomment=hashlib.sha256(tokens.encode()).hexdigest(),
                lines=len(text.splitlines()),line_sha256=[hashlib.sha256(row.encode()).hexdigest()
                                                         for row in text.splitlines()])


def manifests(raw,names,read):
    result={}
    for line in raw.splitlines():
        if not line.startswith('file '):
            continue
        tokens=shlex.split(line)
        path=next((tok[5:] for tok in tokens if tok.startswith('path=')),None)
        if path not in names:continue
        blob=read(path)
        # Compare only a file-content digest. Never compare a compressed
        # transport digest, or a gelf hash, with an entire installed ELF.
        checks={}
        if re.fullmatch('[a-f0-9]{40}',tokens[1]):
            checks['sha1']=tokens[1]
        for field in tokens:
            match=re.fullmatch(r'pkg.content-hash=file:(sha256|sha512t_256):([a-f0-9]{64})',field)
            if match:
                checks[match[1].replace('sha512t_256','sha512_256')]=match[2]
        matched={alg:hashlib.new(alg,blob).hexdigest()==v for alg,v in checks.items()
                 if alg in hashlib.algorithms_available}
        row=dict(sha256=hashlib.sha256(blob).hexdigest(),content_checked=matched)
        require(path not in result or result[path]==row,'ambiguous IPS action')
        result[path]=row
    return result


def guest():
    require(platform.system()=='SunOS' and Path.cwd()==Path('/var/tmp/oi-gpu.native/components'),
            'disposable guest only')
    rows={}
    for package in ips.TARGET:
        try:
            t=sp.run(['/usr/bin/pkg','contents','-m',package],text=True,stdout=sp.PIPE,
                     stderr=sp.PIPE,timeout=90,env=dict(os.environ,LC_ALL='C'))
            names={n for n,k in TARGETS.items() if k==package}
            files=manifests(t.stdout,names,lambda path:(Path('/')/path).read_bytes())
            rows[package]=dict(rc=t.returncode,files=files,missing=sorted(names-set(files)))
        except (ValueError,OSError,sp.TimeoutExpired) as exc:
            rows[package]=dict(error=type(exc).__name__)
    full=all(row.get('rc')==0 and not row['missing'] and
        all(a['content_checked'] and all(a['content_checked'].values()) for a in row['files'].values())
        for row in rows.values())
    return dict(packages=rows,guest_files='MATCH' if full else 'INCOMPLETE OR DIFFERENT',
                param=signature(Path('/usr/include/sys/param.h').read_bytes()),owner='BLOCKED')


if __name__=='__main__':
    require(len(sys.argv)==2 and sys.argv[1] in ('guest','answer','param'),'mode')
    if sys.argv[1]=='answer':result=answer(sys.stdin.read())
    if sys.argv[1]=='param':result=signature(sys.stdin.buffer.read())
    if sys.argv[1]=='guest':result=guest()
    print(json.dumps(result,indent=2,sort_keys=True))
