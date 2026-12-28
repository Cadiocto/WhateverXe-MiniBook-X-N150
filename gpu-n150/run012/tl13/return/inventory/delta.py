# SPDX-License-Identifier: MIT
"""OpenIndiana c893. Lab inventory only. All identifiers remain in memory."""
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import uuid
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tl11'/'recovery'/'preflight'))
import check1a as c

UNKNOWN = 'UNVERIFIED'
GLOBAL = uuid.UUID('8be4df61-93ca-11d2-aa0d-00e098032b8c').bytes_le
LEAF = re.compile(r'/dev/dsk/(c\d+(?:t[0-9A-Fa-f]+)?d\d+s\d+)')
LABEL = 256*1024
PAD = 8192
# c893 sys/efiio.h, sys/ioccom.h, EFIIOC_VAR_GET on little-endian i86pc.
REQUEST = struct.Struct('<QI16sIQQ')
GET = 0xc0000000 | (REQUEST.size<<16) | (ord('e')<<8) | 4


def require(ok):
    if not ok:
        raise ValueError('unsupported inventory')


def variable(fd, name):
    require(re.fullmatch('Boot(Current|Order|Next|[0-9A-F]{4})',name))
    encoded = (name+'\0').encode('utf-16le')
    text = ctypes.create_string_buffer(encoded)
    value = ctypes.create_string_buffer(65536)
    req = bytearray(REQUEST.pack(ctypes.addressof(text),len(encoded),GLOBAL,0,
                                 ctypes.addressof(value),len(value)))
    try:
        fcntl.ioctl(fd,GET,req,True)
    except FileNotFoundError:
        # Distinguish the firmware's EFI_NOT_FOUND from a denied read.
        return None
    size = REQUEST.unpack(req)[5]
    require(size<=len(value))
    return value.raw[:size]


def load_option(blob):
    require(blob and len(blob)>=12)
    flags,n = struct.unpack_from('<IH',blob)
    pos = 6
    while pos+2<=len(blob) and blob[pos:pos+2]!=b'\0\0':
        pos+=2
    pos+=2
    end = pos+n
    require(n>=4 and end<=len(blob))
    part = None
    path = None
    while pos<end:
        require(pos+4<=end)
        typ,sub,size = struct.unpack_from('<BBH',blob,pos)
        require(4<=size<=end-pos)
        node = blob[pos:pos+size]
        pos+=size
        if typ==4 and sub==1:
            require(part is None and size==42 and node[40:42]==b'\x02\x02')
            require(any(node[24:40]))
            part = (node[24:40],*struct.unpack_from('<IQQ',node,4))
        elif typ==4 and sub==4:
            require(path is None and size>=8 and node[-2:]==b'\0\0')
            path = node[4:-2].decode('utf-16le').lower().replace('\\','/')
            require('\0' not in path and path.endswith('.efi'))
        elif typ==127:
            require(sub==255 and size==4 and pos==end)
            return bool(flags&1),part,path
    raise ValueError('unterminated EFI option')


def route(read):
    current = read('BootCurrent')
    order = read('BootOrder')
    require(current and len(current)==2 and order and 2<=len(order)<=1024 and len(order)%2==0)
    active = int.from_bytes(current,'little')
    seq = struct.unpack('<%dH'%(len(order)//2),order)
    require(len(set(seq))==len(seq))
    nxt = read('BootNext')
    require(nxt is None or len(nxt)==2)
    entry = read('Boot%04X'%active)
    enabled,part,path = load_option(entry)
    # Return the private raw values only to the local stability check.
    return (dict(current_active=enabled, current_first=seq[0]==active,
                 order_entries=len(seq), boot_next='PENDING' if nxt is not None else 'absent',
                 gpt_path=part is not None, file_path=path is not None,
                 loader_name='illumos' if path=='/efi/illumos/loader64.efi' else 'other/unknown',
                 esp_identity=UNKNOWN),
            (current,order,nxt,entry))


def firmware():
    try:
        fd = os.open('/dev/efi',os.O_RDONLY)
        try:
            return route(lambda name:variable(fd,name))
        finally:
            os.close(fd)
    except (OSError,ValueError,struct.error):
        return UNKNOWN,None


def leaf_names(lines,pool):
    names=[]
    found=False
    done=False
    header=False
    for line in lines:
        cols=line.split()
        if not cols:
            continue
        if cols[:2]==['NAME','STATE']:
            require(not header)
            header=True
        elif header:
            if cols[0]=='errors:':
                done=True
                break
            require(len(cols)>=5 and cols[1]=='ONLINE')
            if not found:
                require(cols[0]==pool)
                found=True
                continue
            if re.fullmatch(r'(?:mirror|raidz[123])-[0-9]+',cols[0]):
                continue
            match=LEAF.fullmatch(cols[0])
            require(match and match[1] not in names)
            names.append(match[1])
    require(found and done and 0<len(names)<=64)
    return sorted(names)


def classify(block):
    require(len(block)==PAD)
    # Do not infer integrity or absence of deferred choices from a text
    # search. A positive marker is actionable even when import is unknown.
    version=int.from_bytes(block[:8],'big')
    body=block[8:-40]
    if b'bootonce' in body:
        return 'bootonce-marker'
    if b'nvstore' in body:
        return 'nvstore-marker'
    if version==0 and not any(body):
        return 'zero-body'
    if version==1:
        return 'packed-unverified'
    return 'raw-or-unknown'


def label_checksum(block,offset):
    require(len(block)==PAD)
    # c893 label verifier uses the byte offset inside each leaf, including
    # vl_pad1. Convert digest words to the byte order identified by zec_magic.
    for endian in ('<','>'):
        if block[-40:-32]!=struct.pack(endian+'Q',0x210da7ab10c7a11):
            continue
        verifier=struct.pack(endian+'4Q',offset,0,0,0)
        digest=hashlib.sha256(block[:-32]+verifier).digest()
        return struct.pack(endian+'4Q',*struct.unpack('>4Q',digest))==block[-32:]
    return False


def keys(body):
    """Bounded top-level check of the c893 loader's XDR string choices."""
    require(len(body)>=20 and body[0]==1 and body[1] in (0,1)
            and body[2:12]==bytes(9)+b'\1')
    pos=12
    names=set()
    while pos+8<=len(body):
        size,decoded=struct.unpack_from('>II',body,pos)
        if size==decoded==0:
            return names
        end=pos+size
        require(24<=size and size%4==0 and 16<=decoded<=65536 and end<=len(body))
        length=struct.unpack_from('>I',body,pos+8)[0]
        require(0<length<=size-20)
        name=body[pos+12:pos+12+length]
        require(b'\0' not in name and name not in names)
        names.add(name)
        value=pos+12+((length+3)&~3)
        kind,count=struct.unpack_from('>II',body,value)
        value+=8
        if name in (b'illumos:bootonce',b'freebsd:bootonce'):
            require(kind==9 and count==1 and end>=value+4)
            n=struct.unpack_from('>I',body,value)[0]
            require(n>0 and value+4+((n+3)&~3)==end
                    and b'\0' not in body[value+4:value+4+n])
        pos=end
    raise ValueError('truncated label')


def inspect_block(block,offset):
    fallback=classify(block)
    result={'signature':fallback,'checksum':label_checksum(block,offset),'key':UNKNOWN}
    if not result['checksum'] or int.from_bytes(block[:8],'big')!=1:
        return result
    try:
        names=keys(block[8:-40])
        if names & {b'illumos:bootonce',b'freebsd:bootonce'}:
            result['key']='PENDING'
        elif names & {b'illumos:nvstore',b'freebsd:nvstore',b'grub:envmap'}:
            result['key']='review-overrides'
        else:
            result['key']='no-top-level-bootonce'
    except ValueError:
        pass
    return result


def inspect_leaf(name):
    require(LEAF.fullmatch('/dev/dsk/'+name))
    fd=os.open('/dev/rdsk/'+name,os.O_RDONLY|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        require(stat.S_ISCHR(st.st_mode))
        size=st.st_size//LABEL*LABEL
        require(size>=4*LABEL)
        return tuple((os.pread(fd,PAD,i+PAD),i+PAD)
                     for i in (0,LABEL,size-2*LABEL,size-LABEL))
    finally:
        os.close(fd)


def labels(root):
    values=[]
    if not root:
        return UNKNOWN,None
    pool=root.split('/')[0]
    try:
        names=leaf_names(c.run(['/usr/sbin/zpool','status','-P',pool]),pool)
    except ValueError:
        return UNKNOWN,None
    rows=[]
    for name in names:
        try:
            blocks=inspect_leaf(name)
            rows.append([inspect_block(b,offset) for b,offset in blocks])
            values.append(blocks)
        except (OSError,ValueError):
            rows.append([UNKNOWN]*4)
            values.append(None)
    same=UNKNOWN
    if all(values):
        same=len({block[:-40] for row in values for block,offset in row})==1
    return dict(leaves=rows, equal_body=same,full_import=UNKNOWN),(names,values)


def overrides(path):
    try:
        before=os.lstat(path)
    except FileNotFoundError:
        return 'absent',None
    except OSError:
        return UNKNOWN,None
    try:
        require(stat.S_ISREG(before.st_mode) and before.st_size<=131072)
        with open(path,'rb') as f:
            after=os.fstat(f.fileno())
            require((before.st_dev,before.st_ino)==(after.st_dev,after.st_ino))
            data=f.read(131073)
            require(len(data)==before.st_size)
        lines=[s.strip().lower() for s in data.splitlines()
               if s.strip() and not s.lstrip().startswith(b'#')]
        flag=any(re.search(rb'boot|root|currdev|loaddev|include|conf_files|menu|kernel',s)
                 for s in lines)
        return ('review-boot-settings' if flag else 'present-unverified'),data
    except (OSError,ValueError):
        return UNKNOWN,None



def esp_gpt(read):
    """Read primary GPT only. No partition contents, file names or writes."""
    page=read(0,8192)
    require(len(page)==8192)
    detected=[i for i in [512,4096] if page[i:i+8]==b'EFI PART']
    require(len(detected)==1)
    sector=detected[0]
    n,crc=struct.unpack_from('<II',page,sector+12)
    require(92<=n<=sector)
    header=bytearray(page[sector:sector+n])
    header[16:20]=bytes(4)
    require(zlib.crc32(header)==crc and struct.unpack_from('<Q',header,24)[0]==1)
    first,entries,width,expect=struct.unpack_from('<QIII',header,72)
    require(2<=first<=2048 and 0<entries<=4096 and 128<=width<=1024 and width%8==0)
    n=entries*width
    require(first*sector+n<=8*1024*1024)
    table=read(first*sector,((n+sector-1)//sector)*sector)[:n]
    require(len(table)==n and zlib.crc32(table)==expect)
    esp=uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le
    out=[]
    for i in range(entries):
        entry=table[i*width:(i+1)*width]
        if entry[:16]==esp:
            begin,end=struct.unpack_from('<QQ',entry,32)
            require(any(entry[16:32]) and begin<=end)
            out.append((entry[16:32],i+1,begin,end-begin+1))
    return out


def esp_match(private,raw):
    if not private or not raw:
        return UNKNOWN
    _,part,_=load_option(private[3])
    if not part:
        return UNKNOWN
    rows=[]
    disks={name.rsplit('s',1)[0] for name in raw[0]}
    for disk in sorted(disks):
        try:
            require(re.fullmatch(r'c\d+(?:t[0-9A-Fa-f]+)?d\d+',disk))
            fd=os.open('/dev/rdsk/'+disk+'p0',os.O_RDONLY|os.O_NONBLOCK)
            try:
                require(stat.S_ISCHR(os.fstat(fd).st_mode))
                rows.extend(esp_gpt(lambda off,size:os.pread(fd,size,off)))
            finally:
                os.close(fd)
        except (ValueError,OSError):
            return UNKNOWN
    return 'one-root-disk-match' if rows.count(part)==1 else 'missing-or-ambiguous'


def snapshot():
    listing=c.read_mounts()
    mounts=c.parse_mounts(listing)
    root=mounts.get('/',('',))[0]
    boot=c.run(['/usr/sbin/zpool','get','-H','-o','value','bootfs',root.split('/')[0]]) if root else []
    outside=[(src,kind,opts) for src,kind,opts in mounts.values()
             if (kind=='zfs' and src!=root and not src.startswith(root+'/'))
             or kind in ('lofs','autofs','nfs','nfs3','nfs4','smbfs','pcfs','ufs')]
    efi,private=firmware()
    disks,raw=labels(root)
    if private:
        efi["esp_identity"]=esp_match(private,raw)
    configs=[overrides(p) for p in ('/boot/loader.conf','/boot/loader.conf.local')]
    report=dict(efi=efi,bootfs=c.bootfs(root,boot),labels=disks,
                override_files=[s for s,_ in configs],
                other_mounts=len(outside) if mounts else UNKNOWN,
                other_not_explicit_ro=sum('ro' not in opts or 'rw' in opts
                                          for _,_,opts in outside) if mounts else UNKNOWN,
                hardware='HOLD', recovery=UNKNOWN)
    return report,(listing,boot,private,raw,configs)


def main():
    if (len(sys.argv)!=1 or sys.platform!='sunos5' or os.uname().machine!='i86pc'
            or os.getuid()!=os.geteuid() or c.run(['/usr/bin/zonename'])!=['global']):
        print('OpenIndiana global zone only. HOLD.')
        return 2
    first=snapshot()
    if first!=snapshot():
        print('Unstable inventory. HOLD.')
        return 3
    print(json.dumps(first[0],sort_keys=True,indent=2))
    return 0


if __name__=='__main__':
    sys.exit(main())
