"""Read the Xorg binary info markers defined by xf86Module.h for this LP64 build."""
from pathlib import Path
import hashlib,json,re,struct,sys,zipfile
from contract import require,ABI
MAGIC=struct.pack('<II',0xef23fdc5,0x10dc023a)
VERSIONS={'modesetting_drv.so':('VIDEODRV','X.Org Video Driver',[1,21,1]),
          'libglx.so':('EXTENSION','X.Org Server Extension',[1,0,0]),
          'libglamoregl.so':('ANSIC','X.Org ANSI C Emulation',[1,0,1])}
BASE='e09818b0094f928f7e85526cf58cd574f5273492d1a6c239e42b4139c94bbb6b'


def compatible(candidate,server):
    # loadmod.c 451-487, LDR_OPT_ABI_MISMATCH_NONFATAL deliberately excluded.
    return candidate[0]==server[0] and candidate[1]<=server[1]


def record(name,buf,spec=None):
    kind,label,v=VERSIONS[name] if spec is None else spec
    require(buf[:6]==b'\x7fELF\x02\x01' and buf[16:20]==b'\x03\x00\x3e\x00','amd64 ET_DYN')
    require(buf.count(MAGIC)==1 and label.encode()+b'\0' in buf,'binary info '+name)
    off=buf.index(MAGIC)
    require(off>=16 and off%8==0 and len(buf)>=off+56,'short version')
    current,a,b,d,abi=struct.unpack_from('<IBBH8xI',buf,off+8)
    return dict(marker=off,current=current,version=[a,b,d],kind=kind,
                abi=[abi>>16,abi&65535],sha256=hashlib.sha256(buf).hexdigest())


def check(records,original):
    require(set(records)==set(VERSIONS),'module list')
    for name,row in records.items():
        kind,_,version=VERSIONS[name]
        require(row['kind']==kind and row['current']==12101025 and row['version']==version
                and row['abi']==ABI[kind] and row['marker']>=16 and row['marker']%8==0
                and row['sha256']==original[name],'module version '+name)
    return records


def inputs(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==BASE,'wrong snapshot')
    rows=set()
    pattern=(rb'Module (hotkey|kbd|mouse): vendor="X.Org Foundation"\n[^\n]*compiled for ([0-9.]+), '
             rb'module version = ([0-9.]+)\n[^\n]*Module class: X.Org XInput Driver\n'
             rb'[^\n]*ABI class: X.Org XInput driver, version ([0-9.]+)\n')
    with zipfile.ZipFile(path) as z:
        for entry in z.infolist():
            if entry.file_size<3000000:
                rows.update(re.findall(pattern,z.read(entry)))
    require({k for k,*v in rows}=={b'hotkey',b'kbd',b'mouse'} and len(rows)==3,'input references')
    result={}
    for k,target,version,value in sorted(rows):
        bits=list(map(int,value.split(b'.')))
        require(len(bits)==2,'ABI')
        result[k.decode()]=dict(target=target.decode(),version=version.decode(),abi=bits,
                version_compatible=compatible(bits,ABI['XINPUT']),loaded_by_new_server='NOT TESTED')
    return dict(baseline=BASE,modules=result)


if __name__=='__main__':
    print(json.dumps(inputs(Path(sys.argv[1])),indent=2,sort_keys=True))
