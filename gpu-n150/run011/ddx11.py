"""Static DDX imports versus the actual server export table. No dlopen or devices."""
import hashlib,json,re,struct,sys,tarfile
from pathlib import Path
import profiles11 as p
from git11 import sha,read,require


def symbols(b):
    require(b[:6]==b'\x7fELF\x02\x01' and b[18:20]==b'\x3e\x00' and len(b)>=64,'ELF')
    start,=struct.unpack_from('<Q',b,40)
    step,n=struct.unpack_from('<HH',b,58)
    require(step==64 and 0<n and start+n*step<=len(b),'section table')
    sections=[struct.unpack_from('<IIQQQQIIQQ',b,start+i*step) for i in range(n)]
    dyn,=[r for r in sections if r[1]==11]
    offset,size,link=dyn[4:7]
    require(link<n and sections[link][1]==3 and dyn[9]==24 and not size%24 and
            offset+size<=len(b),'dynsym')
    base,length=sections[link][4:6]
    require(base+length<=len(b),'dynstr')
    result={'exports':{},'strong':{},'weak':{}}
    for pos in range(offset,offset+size,24):
        index,info,vis,section,value,extent=struct.unpack_from('<IBBHQQ',b,pos)
        bind,kind=info>>4,info&15
        if bind not in (1,2) or vis&3 not in (0,3):continue
        end=b.find(b'\0',base+index,base+length)
        require(0<index<length and end>base+index,'symbol name')
        name=b[base+index:end].decode()
        group=result['exports' if section else 'strong' if bind==1 else 'weak']
        require(name not in group,'duplicate symbol')
        group[name]=[kind,extent]
    return result


def compare(name,driver,server,libs):
    entry=name.split('_')[0]+'ModuleData'
    require(driver['exports'].get(entry)==[1,24],'module entry')
    names=set(driver['strong'])
    found=names & set(server['exports'])
    extra=sorted(names-found)
    shared={'xf86AddInputDriver','xf86Msg'}
    mandatory=shared|({'xf86PostMotionEvent','xf86PostButtonEvent'} if name=='mouse_drv.so'
                      else {'xf86PostKeyboardEvent'})
    require(mandatory<=found and not any(re.match('(?:xf86|Xisb|dix|XI[A-Z])',k) for k in extra),
            'Xorg interfaces missing')
    for k in found:
        needed=driver['strong'][k][0]
        require(not needed or server['exports'][k][0]==needed,'type '+k)
    if any(n.startswith('di_') for n in extra):require('libdevinfo.so.1' in libs,'device information library')
    return dict(entry=entry,required=len(names),xorg_exports=sorted(found),other_required=extra,
                weak=sorted(driver['weak']),runtime_load='NOT TESTED')


def audit(path,report):
    require(sha(path)==report['archive'],'tree digest')
    server='bin/Xorg'
    objects={server}|{p.INPUT+n for n in p.DDX if p.INPUT+n in report['files']}
    tables={}
    with tarfile.open(path,'r|xz') as t:
        for m in t:
            if m.name in objects:
                require(m.name not in tables and m.isfile(),'duplicate or non-regular file')
                data=t.extractfile(m).read()
                require(hashlib.sha256(data).hexdigest()==report['files'][m.name]['sha256'],'object identity')
                tables[m.name]=symbols(data)
    require(set(tables)==objects,'missing ELF')
    libs=report['files'][server]['dynamic']['resolution']
    return {Path(k).name:compare(Path(k).name,tables[k],tables[server],libs)
            for k in sorted(objects-{server})}


if __name__=='__main__':
    arc,manifest=map(Path,sys.argv[1:])
    print(json.dumps(audit(arc,read(manifest)),indent=2,sort_keys=True))
