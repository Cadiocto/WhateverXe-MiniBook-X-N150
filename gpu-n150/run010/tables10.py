"""Static inspection only. Decode two ET_REL tables, never load a module."""
from pathlib import Path
import hashlib, json, re, struct, subprocess as sp, sys, tempfile
HERE=Path(__file__).resolve().parent
REFERENCE=HERE.parent/'evidence/run010'
FLAGS={'0':0, 'DRM_AUTH':1, 'DRM_MASTER':2, 'DRM_ROOT_ONLY':4, 'DRM_RENDER_ALLOW':32}
PINS={'drm.h':'51fb1105a52c2085e6bdf4d6a3be347dfe8097d2375d8720d63106cc59f3fb6b',
      'drm_mode.h':'d31f97c9f3bab0966f2877c4426e65e5553345a5251d6e7c7627ed980e38169f',
      'i915_drm.h':'6a6c165125a03132fc6f616cd0dc7938b7d8a81b01073e19f8b9fd4bcbc19e0e',
      'i915_driver.c':'197a0567eda8b3b92b482846dde07c5fe632040582f2f1970f82384ae7f9e1bf'}


def check(condition,label):
    if not condition:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


OVERLAY=HERE/'uapi'
UAPI={'bits.h':'384a342b436c974782d101b5ba6e43d35c23d93de0f6530b22b513d46ff094e8',
      'const.h':'806c87c44e0a1a267b996c669ef36faeec94fee46bc4513f0d332d2169718855'}


def overlay(root):
    for name,pin in UAPI.items():
        path=root/'linux'/name
        check(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==pin,name)
    return root


def reference(headers,source,report=None):
    private=overlay(OVERLAY)
    for name,pin in PINS.items():
        check(sha((source if name.endswith('.c') else headers/name).read_bytes())==pin,name)
    rows=re.findall(r'DRM_IOCTL_DEF_DRV\((\w+), (\w+), ([\w|]+)\)',source.read_text())
    check(len(rows)==59 and len({n for n,_,_ in rows})==59,'source rows')
    # Use Linux headers for sizes and directions, then translate the encoding
    # (Linux IOC_WRITE = 1, IOC_READ = 2) to the illumos sys/ioccom.h layout.
    code=['#include <stddef.h>','#include <stdio.h>','#include "i915_drm.h"',
          '_Static_assert(sizeof(void*)==8 && sizeof(drm_i915_getparam_t)==16 && '
          'offsetof(drm_i915_getparam_t,value)==8 && I915_PARAM_HAS_BSD==10,"LP64");',
          '_Static_assert(__GENMASK(15,0)==65535UL && sizeof(__u64)==8,"Linux UAPI");',
          'int main(void) {']
    for name,_,_ in rows:
        code.append('printf("%08x\\n",(unsigned)DRM_IOCTL_'+name+');')
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/'header'
        deps=Path(d)/'header.d'
        sp.run(['cc','-m64','-D__user=','-MD','-MF',deps,'-I',private,'-I',headers,'-x','c','-','-o',exe],check=True,
               text=True,input='\n'.join(code+['return 0;}']))
        files=[Path(n).resolve() for n in deps.read_text().replace(chr(92)+chr(10),' ').split()[1:]]
        origins={}
        for name in ['linux/bits.h','linux/const.h','linux/types.h','asm/ioctl.h']:
            path,=[f for f in files if f.as_posix().endswith('/'+name)]
            if path.name in UAPI:
                check(path==(private/name).resolve(),'foreign '+name)
            origins[name]=dict(source='private' if path.name in UAPI else 'host',sha256=sha(path.read_bytes()))
        if report is not None:
            report.write_text(json.dumps(origins,indent=2)+'\n')
        words=sp.check_output([exe],text=True).splitlines()
    result=[]
    for (name,func,flags),word in zip(rows,words,strict=True):
        val=int(word,16)
        check(val&0xff00==0x6400 and val&0x3f000000==0,'layout '+name)
        cmd=(val&0xffffff)|[0x20000000,0x80000000,0x40000000,0xc0000000][val>>30]
        result.append(dict(name=name,handler=func,cmd='%08x'%cmd,flags=sum(FLAGS[n] for n in flags.split('|'))))
    check(result[6]==dict(name='I915_GETPARAM',handler='i915_getparam_ioctl',cmd='c0106446',flags=32),
          'GETPARAM header')
    return result


def decode(raw):
    check(raw[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',raw,16)==(1,62),'ET_REL amd64')
    offset,=struct.unpack_from('<Q',raw,40)
    width,count,_=struct.unpack_from('<HHH',raw,58)
    check(width==64 and 0<count<65535 and offset+count*width<=len(raw),'section headers')
    sections=[struct.unpack_from('<IIQQQQIIQQ',raw,offset+i*64) for i in range(count)]
    def content(index):
        sec=sections[index]
        check(sec[4]+sec[5]<=len(raw),'ELF section')
        return raw[sec[4]:sec[4]+sec[5]]
    symidx,=[i for i,s in enumerate(sections) if s[1]==2]
    strings=content(sections[symidx][6])
    def symbol(i):
        check(i<len(strings),'symbol name')
        return strings[i:strings.index(0,i)].decode('ascii')
    syms=[(symbol(n),kind&15,idx,addr,size) for n,kind,_,idx,addr,size
          in struct.iter_unpack('<IBBHQQ',content(symidx))]
    _,_,idx,pos,size,=[s for s in syms if s[:2]==('i915_ioctls',1)][0]
    check(sum(n=='i915_ioctls' for n,*_ in syms)==1 and size==59*24,'table length')
    section=content(idx)
    table=section[pos:pos+size]
    check(len(table)==size and sections[idx][1]==1 and not sections[idx][2]&1,'table storage')
    rel={}
    for i,sec in enumerate(sections):
        if sec[1]!=4 or sec[7]!=idx:
            continue
        check(sec[6]==symidx,'relocation symbols')
        for where,info,addend in struct.iter_unpack('<QQq',content(i)):
            if not (pos<=where<pos+size):
                continue
            check(info&0xffffffff==1 and where not in rel,'R_AMD64_64')
            name,kind,target,value,_=syms[info>>32]
            rel[where]=(name,kind,target,value+addend)
    rows=[]
    for i,(cmd,flags,fp,label) in enumerate(struct.iter_unpack('<IIQQ',table)):
        off=pos+i*24
        check(fp==label==0,'RELA slots')
        name,kind,num,addr=rel[off+8]
        if kind==3:
            names=[v[0] for v in syms if v[1:4]==(2,num,addr)]
            check(len(names)==1,'section function')
            name=names[0]
        else:
            check(kind in (0,2),'handler')
        _,_,num,addr=rel[off+16]
        data=content(num)
        label=data[addr:data.index(0,addr)].decode('ascii')
        rows.append(dict(name=label,handler=name,cmd='%08x'%cmd,flags=flags))
    check(len(rel)==118,'relocations')
    return dict(sha256=sha(raw),section=idx,section_sha256=sha(section),start=pos,
                bytes=size,table_sha256=sha(table),rows=rows)


def verify(ev):
    if json.loads((ev/'request.json').read_bytes())['stage']=='R10-K02':
        first=(ev/'uapi-prepare.json').read_bytes()
        check(first==(ev/'uapi-inspect.json').read_bytes(),'header dependency drift')
        actual=json.loads(first)
        host={'linux/types.h','asm/ioctl.h'}
        check(type(actual) is dict and set(actual)==host|{'linux/'+key for key in UAPI},'UAPI set')
        for name in host:
            row=actual[name]
            check(type(row) is dict and set(row)=={'source','sha256'} and row['source']=='host'
                  and re.fullmatch('[a-f0-9]{64}',row['sha256']),'host UAPI '+name)
        for name,pin in UAPI.items():
            check(actual['linux/'+name]==dict(source='private',sha256=pin),'UAPI origin')
    inventory=json.loads((ev/'isolated/inspection.json').read_bytes())
    proof=json.loads((ev/'tables10.json').read_bytes())
    ref=json.loads((REFERENCE/'commands.json').read_bytes())
    check(set(proof)==set(inventory)=={'headless','display'},'profiles')
    for key,r in proof.items():
        check(r['sha256']==inventory[key]['sha256'] and inventory[key]['result']=='PASS','ELF identity')
        sections=json.loads((ev/'isolated'/(key+'-sections.json')).read_bytes())
        check(sections[r['section']]['sha256']==r['section_sha256'],'section identity')
        check(r['rows']==ref and len(ref)==59 and r['bytes']==1416,'actual cmd/flags/handler '+key)
        table=b''.join(struct.pack('<IIQQ',int(x['cmd'],16),x['flags'],0,0) for x in ref)
        check(sha(table)==r['table_sha256'],'table bytes')
        rel=(ev/'isolated'/key/'elfdump-r.txt').read_text()
        hit,=re.findall(r'R_AMD64_64\s+(0x[0-9a-f]+)\s+0\s+\.rela.rodata\s+i915_getparam_ioctl\s*$',rel,re.M)
        check(int(hit,16)==r['start']+152,'GETPARAM position')
    check((ev/'dispatch10.log').read_bytes()==(REFERENCE/'dispatch.log').read_bytes(),'dispatcher replay')
    return proof['display']['rows'][6]


def collect(preflight=False):
    root=Path('inputs/drm/usr/src/contrib/linux')
    ref=reference(root/'include/uapi/drm',root/'drivers/gpu/drm/i915/i915_driver.c',
                  Path('evidence')/('uapi-prepare.json' if preflight else 'uapi-inspect.json'))
    check(ref==json.loads((REFERENCE/'commands.json').read_bytes()),'header comparison')
    if preflight:
        print('private Linux UAPI verified, 59 commands match')
        return
    results={n:decode((Path('static-inputs/isolated')/n).read_bytes()) for n in ('headless','display')}
    Path('evidence/tables10.json').write_text(json.dumps(results,indent=2)+'\n')
    print(verify(Path('evidence')))


if __name__=='__main__':
    if len(sys.argv)==3:
        print(json.dumps(reference(*map(Path,sys.argv[1:])),indent=2))
    else:
        collect(sys.argv[1:]==['--preflight'])
