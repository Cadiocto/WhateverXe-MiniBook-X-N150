"""Static host checks. Never publish raw staging or provider objects."""
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import struct
import kfpu

E=Path('evidence')
S=Path('static-inputs')
O=Path('outputs')
NEED={
 'drm_core':['fs/specfs'],
 'linuxkpi':['misc/drm_core'],
 'drm_helpers':['misc/linuxkpi'],
 'drm_kms':['misc/drm_core','misc/linuxkpi','misc/drm_helpers'],
 'headless':['misc/drm_core','misc/linuxkpi','misc/drm_helpers'],
 'display':['misc/drm_core','misc/linuxkpi','misc/drm_helpers','misc/drm_kms','misc/gfx_private']
}


def section_inventory(path):
    data=path.read_bytes()
    if data[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',data,18)[0]!=62:
        raise ValueError('Expected ELF64 AMD64')
    table=struct.unpack_from('<Q',data,40)[0]
    width,count,names=struct.unpack_from('<HHH',data,58)
    if width!=64 or not 0<names<count:
        raise ValueError('Unexpected ELF section table')
    entries=[struct.unpack_from('<IIQQQQ',data,table+i*width) for i in range(count)]
    start,size=entries[names][4:]
    strings=data[start:start+size]
    out=[]
    for i,(idx,kind,flags,addr,off,size) in enumerate(entries):
        name=strings[idx:].split(b'\0',1)[0].decode('ascii')
        if kind!=8 and off+size>len(data):
            raise ValueError('truncated '+name)
        out.append(dict(index=i,name=name,flags=flags,type=kind,size=size,
                        sha256=None if kind==8 else hashlib.sha256(data[off:off+size]).hexdigest()))
    return out


def symbols(path):
    listing=sp.check_output(['readelf','-Ws',str(path)],text=True,errors='replace')
    (E/(path.name+'-readelf-symbols.txt')).write_text(listing)
    refs, defs, weak=set(),set(),set()
    for line in listing.splitlines():
        p=line.split()
        if len(p)<8 or not p[0].endswith(':') or p[4] not in ('GLOBAL','WEAK'):
            continue
        if p[6]=='UND':
            (weak if p[4]=='WEAK' else refs).add(p[7])
        elif p[5] in ('DEFAULT','PROTECTED'):
            defs.add(p[7])
    return refs,defs,weak


def disassemble(path):
    proc=sp.run(['objdump','-d','-w','--no-show-raw-insn',str(path)],
                stdout=sp.PIPE,stderr=sp.PIPE,text=True,check=True)
    bad=[]
    for line in proc.stdout.splitlines():
        m=re.match(r'^\s*[a-f0-9]+:\s+(\S+)',line)
        if not m:
            continue
        op=m[1]
        if (re.search(r'%(?:[xyz]mm\d+|mm\d+|st\b|k[0-7]\b|tmm\d+)',line)
                or re.fullmatch(r'f\w+|emms|vzero\w+|[lv]?dmxcsr|stmxcsr|xsave\w*|xrstor\w*|\(bad\)|\.byte',op)):
            bad.append(line)
    return bad


def main():
    E.mkdir(exist_ok=True)
    O.mkdir(exist_ok=True)
    mods={p.name:p for p in (S/'modules').glob('*')}
    providers={p.name:p for p in (S/'providers').glob('*')}
    definitions={}
    for name,p in {**providers,**mods}.items():
        refs,defs,weak=symbols(p)
        definitions[name]=defs
        (E/(name+'-sections.json')).write_text(json.dumps(section_inventory(p),indent=2)+'\n')
        for group,values in [('exports',defs),('imports',refs),('weak',weak)]:
            (E/(name+'-'+group+'.txt')).write_text(''.join(v+'\n' for v in sorted(values)))
    summary={}
    for name,expected in NEED.items():
        if name not in mods:
            summary[name]={'result':'MISSING'}
            continue
        p=mods[name]
        h=sp.check_output(['readelf','-hW',str(p)],text=True)
        sections=sp.check_output(['readelf','-SW',str(p)],text=True)
        dyn=(E/name/'elfdump-d.txt').read_text(errors='replace')
        needed=[w[3] for w in (x.split() for x in dyn.splitlines()) if len(w)>=4 and w[1]=='NEEDED']
        rel=sp.check_output(['readelf','-Wr',str(p)],text=True,errors='replace')
        reloc=sorted(set(re.findall(r'\bR_X86_64_\w+',rel)))
        unknown=set(reloc)-{'R_X86_64_64','R_X86_64_32S','R_X86_64_32','R_X86_64_PC32',
                            'R_X86_64_PLT32','R_X86_64_PC64','R_X86_64_NONE'}
        bad=disassemble(p)
        (E/name/'instructions-flagged.txt').write_text('\n'.join(bad))
        refs,defs,weak=symbols(p)
        missing=[]
        allowed=['unix','genunix']+[x.rsplit('/',1)[1] for x in needed]
        with (E/name/'resolution.tsv').open('w') as f:
            for sym in sorted(refs):
                owners=[n for n in allowed if sym in definitions.get(n,set())]
                if not owners:
                    missing.append(sym)
                print(sym,','.join(owners) or 'UNRESOLVED',sep='\t',file=f)
        intervals=kfpu.classify(E,name,bad)
        if bad:
            (E/name/'kfpu.json').write_text(json.dumps(intervals,indent=2))
            with (E/name/'wc-disassembly.txt').open('w') as out:
                for span in intervals or []:
                    start=int(span['start'],16)
                    sp.run(['objdump','-drw','--start-address='+str(start),
                            '--stop-address='+str(start+span['size']),str(p)],stdout=out,check=True)
        checks={'amd64': 'ELF64' in h and 'X86-64' in h and 'REL (Relocatable file)' in h,
                'kmod':'SUNW_KMOD' in dyn, 'needed':sorted(needed)==sorted(expected),
                'entry':{'_init','_info','_fini'}<=defs, 'instructions':intervals is not None, 'strong_imports':not missing,
                'relocations':bool(reloc) and not unknown and 'unrecognized:' not in rel}
        has_ctf='.SUNW_ctf' in sections
        ctf=E/name/'ctf.txt'
        if name=='drm_core':
            checks['ctf']=has_ctf and ctf.is_file() and 'drm_device' in ctf.read_text(errors='replace')
        state={'result':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'ctf_section':has_ctf,
               'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
               'deps':needed,'relocations':reloc,'flagged':len(bad),'imports':len(refs),'exports':len(defs),
               'weak':len(weak),'unresolved':missing}
        summary[name]=state
        (O/(name+'.json')).write_text(json.dumps(state,indent=2)+'\n')
        print(name,state['result'],checks,'unresolved',len(missing),flush=True)
    (E/'inspection.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('ELF inventory', sorted(mods), 'providers',sorted(providers))
    return 0 if all(x['result']=='PASS' for x in summary.values()) else 1


def failure(code):
    result = dict(result='FAIL',code=code,input='evidence/request.json')
    print('inspection FAIL '+code+' · '+result['input'],file=sys.stderr)
    try:
        E.mkdir(exist_ok=True)
        (E/'inspection-error.json').write_text(json.dumps(result,sort_keys=True)+'\n')
    except OSError:
        print('inspection report unavailable',file=sys.stderr)
    return 1


def inspect_request():
    from request_input import pair,RequestError
    ci = Path(__file__).resolve().parent
    try:
        stage = pair(ci/'request.json',E/'request.json')['stage']
    except RequestError as e:
        return failure('REQUEST_'+str(e))
    if stage == 'R12-REPLAY':
        result_path=E/'RUN012-REPLAY-RESULT.json'
        try:
            result=json.loads(result_path.read_text())
        except (OSError,ValueError):
            return failure('MISSING_REPLAY_RESULT')
        if result.get('schema')!='OI-INTEL-N150-RUN012-REPLAY-1' or result.get('stage')!='R12-REPLAY':
            return failure('REPLAY_SCHEMA')
        if result.get('overall')!='PASS' or result.get('failures'):
            return failure('REPLAY_TEST_FAILURE')
        O.mkdir(exist_ok=True)
        inventory={
            'stage':'R12-REPLAY',
            'baseline_commit':result.get('baseline_commit'),
            'baseline_tree':result.get('baseline_tree'),
            'counts':result.get('counts'),
            'overall':'PASS',
            'verify12_full':result.get('results',{}).get('verify12-full',{}).get('status','NOT RUN'),
            'link12_full_cli':result.get('results',{}).get('link12-full-cli',{}).get('status','NOT RUN'),
            'hardware':'NOT TESTED'
        }
        (O/'replay-inventory.json').write_text(json.dumps(inventory,sort_keys=True,indent=2)+'\n')
        return 0
    if stage in ('R11-P01','R11-P02','R11-P03','R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02'):
        return sp.run([sys.executable,'-B',ci.parent/('run012/probe12.py' if stage in ('R12-K01','R12-K02') else 'run012/desktop12.py' if stage.startswith('R12-') else 'run011/desk_trial11.py' if stage in ('R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02') else 'run011/witness11.py' if stage=='R11-P03' else 'run011/ips11.py' if stage=='R11-P02' else 'run011/sources11.py'),'inspect']).returncode
    if stage in ('R11-N01','R11-N02'):
        return sp.run([sys.executable,'-B',ci.parent/'run011/inspect11.py']).returncode
    if stage in ('R10-X01','R10-X02','R10-X03'):
        if not (E/'r8-trials.json').is_file():
            return failure('MISSING_TRIALS')
        check=ci.parent/'run010/inspect10.py'
    elif stage in ('R9-U01','R9-U02','R9-U03','R9-U04','R9-U05'):
        if not (E/'r8-trials.json').is_file():
            return failure('MISSING_TRIALS')
        check=ci.parent/'run009/inspect9.py'
    elif stage in ('R8-S01','R8-S02','R8-S03','R8-S04','R8-S05','R8-S06','R8-S07','R8-S08','R8-S09','R8-S10'):
        if not (E/'r8-trials.json').is_file():
            return failure('MISSING_TRIALS')
        check = ci.parent/'run008/inspect_stack.py'
    elif stage in ('R7-F02','R7-F03'):
        if not (E/'components.json').is_file():
            return failure('MISSING_COMPONENTS')
        check = ci.parent/'run007/focus_check.py'
    else:
        if stage in ('R10-K01','R10-K02'):
            if main() or sp.run([sys.executable,'-B',ci/'isolated.py']).returncode:
                return failure('ISOLATED_CHECK')
            return (0 if sp.run([sys.executable,'-B',ci.parent/'run010/tables10.py']).returncode==0
                    else failure('TABLE_CHECK'))
        rc=main()
        if rc or not stage.startswith(('R5-R','R6-R','R7-R')):
            return rc
        check = ci/'isolated.py'
    return 0 if sp.run([sys.executable,'-B',check]).returncode==0 else failure('CHECK_FAILED')


if __name__=='__main__':
    sys.exit(inspect_request())
