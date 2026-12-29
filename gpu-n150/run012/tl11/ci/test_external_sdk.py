# SPDX-License-Identifier: MIT
"""No executable payloads. Exercise both profile identities through guest and host."""
from pathlib import Path
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'package')]
import external_sdk as ext
import i86pc
import review as rv
from test_review import elf


def put(root,name,data):
    f=root/name
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(data)


def exercise(profile,work):
    proto=work/'input/gate/proto/root_i386'
    e=work/'evidence'
    o=work/'outputs'
    paired=profile=='paired'
    plan=ext.encode(dict(profile=profile,pin=ext.PIN,gate_files_checked=True))
    put(o,'source-proof/profile.json',plan)
    put(e,'profile.json',plan)
    put(e,'sdk-gate-commit.txt',(ext.PIN+'\n').encode())
    put(e,'gate-tl11.diff',b'diff' if paired else b'')
    put(e,'sdk-files.sha256',b'test')
    lines=[]
    for role,relative in ext.CORE.items():
        deps=rv.NEEDED[role]+(rv.PAIRED_ADDS.get(role,()) if paired else ())
        data=elf(executable=role=='unix',child=role!='genunix',deps=deps,
                 paired=paired,definitions=[role],imports={'npe':['pcie_f'],
                 'rootnex':['acpica_f']}.get(role,[]))
        put(proto,relative,data)
        put(o,'shared/sdk/providers/'+role,data)
        lines.append(f'{role}\t{relative}\t{ext.sha(data)}\n')
    put(o,'shared/sdk/providers.tsv',''.join(lines).encode())
    for role,relative in ext.PATHS.items():
        data=elf(child=True,paired=paired,deps=ext.NEEDED[role],
                 definitions=[Path(relative).name+'_f'])
        put(proto,relative,data)
    for label in ('A0','A1'):
        for m in rv.MODULES:
            put(o,label+'/modules/'+m,m.encode())
    ext.capture(proto,e,profile)
    i86pc.publish(profile,o)
    targets=[(e,'evidence'),(o,'outputs')]
    lines=[]
    for d,key in targets:
        lines.extend(ext.sha(f.read_bytes())+'  '+key+'/'+f.relative_to(d).as_posix()+'\n'
                     for f in d.rglob('*') if f.is_file())
    put(e,'SHA256SUMS.txt',''.join(lines).encode())
    archives=[]
    for d,key in targets:
        archives.append(work/(key+'.zip'))
        with zipfile.ZipFile(archives[-1],'w') as z:
            for f in d.rglob('*'):
                if f.is_file():
                    z.write(f,f.relative_to(d))
    checked=ext.offline(profile,*archives)
    assert checked['exports']['npe']['misc/pcie']==1
    assert checked['exports']['rootnex']['misc/acpica']==1
    assert checked['state']=='HOLD'
    def reject(f):
        try:
            f()
        except (ValueError,OSError):
            return
        raise AssertionError('false acceptance')
    reject(lambda:ext.offline('stock' if paired else 'paired',*archives))
    for role,relative in ext.PATHS.items():
        dst=e/ext.PREFIX/Path(relative).name
        body=dst.read_bytes()
        dst.unlink()
        reject(lambda:ext.host(work,profile))
        dst.write_bytes(body+b'changed')
        reject(lambda:ext.host(work,profile))
        dst.write_bytes(body)
        reject(lambda:rv.inspect_elf(elf(child=False),role,sdk_child=True))
    for role in ext.CORE:
        dst=o/'shared/sdk/providers'/role
        body=dst.read_bytes()
        dst.write_bytes(body+b'changed')
        reject(lambda:ext.host(work,profile))
        dst.write_bytes(body)
    print(profile,'26 provider mutations and one wrong profile rejected')


if __name__=='__main__':
    for profile in ('paired','stock'):
        with tempfile.TemporaryDirectory() as work:
            exercise(profile,Path(work))
