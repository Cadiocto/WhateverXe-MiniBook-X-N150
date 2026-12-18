"""One inventory per finished VM. Report independent measurements even on failure."""
from pathlib import Path
import hashlib,json,re,sys,os
import contract as c
from contract import require
import desktop,mesa9,shared_stack
from inspect_stack import load,review
from relocate import PRIVATE,MOVED


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def toolkit(text):
    versions={}
    for name,pattern in [('LLVM',r'^llvm-config found: YES \([^()]+\) (\S+)'),
                         ('Ninja',r'^Found ninja-([0-9.]+) at '),
                         ('SPIRV-Tools',r'^Run-time dependency spirv-tools found: YES (\S+)'),
                         ('LLVMSPIRVLib',r'^Run-time dependency llvmspirvlib found: YES (\S+)')]:
        found=re.findall(pattern,text,re.M)
        if found:
            require(len(set(found))==1,'mixed '+name)
            versions[name]=found[0]
    return versions


def ledger(ev):
    base=review(ev,steps=c.STEPS)
    trials=load(ev/'r8-trials.json')
    status=load(ev/'status.json')
    success=status['execution']=='PASS'
    packages=ev/'packages-before.txt'
    require(digest(packages)==digest(ev/'packages-after.txt'),'package change')
    mesa=desktop.read(ev,'mesa')[1]
    result=dict(stage=status['stage'],execution=status['execution'],guest=base,
                packages=dict(lines=len(packages.read_bytes().splitlines()),sha256=digest(packages)),
                sources=load(ev/'component-sources.json'),toolchain=toolkit(mesa),
                dependencies={k:v.get('root',v['status']) for k,v in load(ev/'r8-inputs.json').items()},
                versions={k:trials[k].get('pkg',{}) for k in ('inventory','final')},
                selected={k:trials[k].get('private_pc',{}) for k in ('xorg','va_x11','interlock')},
                warnings=mesa9.diagnostics(mesa) if trials['mesa']['status']=='PASS' else None,
                units={},guest_elf={},moved={},gpu='NOT TESTED',x_session='NOT TESTED')
    for key,row in trials.items():
        result['units'][key]=[row['status'],row['rc'],row['log_sha256']]
        if row.get('elf_abi'):
            result['module_abi']=row['elf_abi']
        if row['status']!='PASS':
            continue
        log=desktop.read(ev,key)[1]
        direct=desktop.dynamic(log)
        if key in shared_stack.PARTS:
            paths=shared_stack.paths(log,row['objects'])
            for name,obj in row['objects'].items():
                direct[name]=dict(obj,soname=name,runpath=paths[name])
        if key=='interlock' and row.get('installed'):
            result['installed']=row['installed']
        hashes={k:v['sha256'] for k,v in row.get('objects',{}).items()}
        hashes.update(row.get('elf',{}))
        for field,name in [('glx','libglx.so'),('gallium','libgallium-26.2.7.so'),
                           ('iHD','iHD_drv_video.so'),('test_elf','desktop-link.so')]:
            if field in row:hashes[name]=row[field]
        for name,obj in direct.items():
            label=key+'/'+name
            result['guest_elf'][label]=dict(obj,sha256=hashes.get(name))
    runtime=ev/'r9-runtime.json'
    if runtime.exists():
        require(digest(runtime)==trials['relocate']['runtime_sha256'],'relocation inventory')
        data=load(runtime)
        for path,row in data['files'].items():
            before=row['original']
            entry=dict(built=before,relocated=row.get('sha256'))
            result['moved'][path]=entry
            if 'ldd' not in row:
                require(not success,'missing loader measurement')
                continue
            actual={}
            for name,p in re.findall(r'^\s*(\S+)\s+=>\s+(\S+)',row['ldd']['text'],re.M):
                actual[name]=os.path.normpath(p)
            tags={}
            for key,tag in re.findall(r'\]\s+(NEEDED|SONAME|RUNPATH|RPATH)\s+\S+\s+(\S+)',row['dynamic']):
                tags.setdefault(key,[]).append(tag)
            entry.update(tags=tags,ldd_rc=row['ldd']['rc'],paths=actual)
            if success:
                require(all(actual[n]==str(MOVED/PRIVATE[n]) for n in actual if n in PRIVATE),
                        'private provider '+path)
        result['loader_rc']={k:a['rc'] for k,a in data['startup'].items()}
    if success:
        require(not base['failed'] and set(result['moved'])==set(c.RUNTIME),'incomplete')
        require(result['toolchain']=={'LLVM':'21.1.8','Ninja':'1.12.1',
                'SPIRV-Tools':'2026.4.1','LLVMSPIRVLib':'21.1.0.0'},'tools')
    return result


if __name__=='__main__':
    print(json.dumps(ledger(Path(sys.argv[1])),indent=2,sort_keys=True))
