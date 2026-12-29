# SPDX-License-Identifier: MIT
"""Read only the pinned ROTFB #12 ELF as data. No mapping, loading or execution."""
import hashlib
import struct

STOCK='db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720'
VIDEO='X.Org Video Driver'


def require(ok,where):
    if not ok:
        raise ValueError(where)


def decode(data):
    require(len(data)==30504 and hashlib.sha256(data).hexdigest()==STOCK,'stock identity')
    require(data[:9]==b'\x7fELF\x02\x01\x01\x06\x01' and
            struct.unpack_from('<HHI',data,16)==(3,62,1),'Solaris AMD64 ET_DYN')
    ph,sh=struct.unpack_from('<QQ',data,32)
    phsize,np,shsize,ns,names=struct.unpack_from('<5H',data,54)
    require(phsize==56 and shsize==64 and 0<names<ns,'ELF tables')
    segments=[struct.unpack_from('<II6Q',data,ph+phsize*i) for i in range(np)]
    sections=[struct.unpack_from('<II4QII2Q',data,sh+shsize*i) for i in range(ns)]

    def payload(s):
        start,size=s[4:6]
        require(s[1]!=8 and start+size<=len(data),'file section')
        return data[start:start+size]

    def text(table,off):
        end=table.find(b'\0',off)
        require(0<=off<=end,'string extent')
        return table[off:end].decode('ascii')

    names=payload(sections[names])
    index={text(names,s[0]):i for i,s in enumerate(sections)}
    require(len(index)==ns,'duplicate section')

    def address(name,va,length):
        s=sections[index[name]]
        offset=va-s[3]
        require(s[2]&2 and 0<=offset and offset+length<=s[5],'section placement '+name)
        loaded=[h for h in segments if h[0]==1 and h[3]<=va and va+length<=h[3]+h[5]]
        require(len(loaded)==1 and loaded[0][2]+va-loaded[0][3]==s[4]+offset,
                'PT_LOAD placement '+name)
        return payload(s)[offset:offset+length]

    def symbol(table,name,binding,section,size):
        s=sections[index[table]]
        strings=payload(sections[s[6]])
        require(s[9]==24 and s[1] in (2,11),'symbol table')
        rows=[r for r in struct.iter_unpack('<IBBHQQ',payload(s)) if text(strings,r[0])==name]
        require(len(rows)==1,'unique symbol '+name)
        _,info,other,idx,va,length=rows[0]
        require((info,other,idx)==(binding,0,index[section]) and length>0 and
                (size is None or length==size),'symbol type '+name)
        address(section,va,length)
        return va

    slots={}
    for section in ('.SUNW_reloc','.rela.plt'):
        s=sections[index[section]]
        require(s[1]==4 and s[6]==index['.dynsym'] and s[9]==24,'ELF RELA')
        for where,info,addend in struct.iter_unpack('<QQq',address(section,s[3],s[5])):
            require(where not in slots,'duplicate relocation')
            slots[where]=(section,info,addend)

    def relative(where):
        name,info,target=slots[where]
        require(name=='.SUNW_reloc' and info==8 and target>0,'R_X86_64_RELATIVE')
        return target

    def label(where):
        va=relative(where)
        s=sections[index['.rodata']]
        return text(address('.rodata',va,s[3]+s[5]-va),0)

    table='.data.rel.local'
    module=symbol('.dynsym','illumosfbModuleData',0x11,table,24)
    require(module==symbol('.symtab','illumosfbModuleData',0x11,table,24),
            'module symbol mismatch')
    version=relative(module)
    setup=relative(module+8)
    require(version==symbol('.symtab','IlFbVersRec',1,table,72) and
            setup==symbol('.symtab','IlFbSetup',2,'.text',None),'module links')
    require(module+16 not in slots and address(table,module+16,8)==bytes(8),'teardown')
    raw=address(table,version,72)
    require({v-version for v in slots if version<=v<version+72}=={0,8,32,48},
            'version relocation layout')
    tag1,tag2,xorg,major,minor,patch=struct.unpack_from('<IIIBBH',raw,16)
    abi=struct.unpack_from('<I',raw,40)[0]
    require((tag1,tag2)==(0xef23fdc5,0x10dc023a) and raw[56:]==bytes(16),'version markers')
    require((label(version),label(version+8))==('illumosfb','illumos') and
            (major,minor,patch)==(0,1,0),'driver version')
    require(label(version+32)==label(version+48)==VIDEO,'video class')
    return dict(sha256=STOCK,bytes=len(data),format='Solaris ELF64 AMD64 ET_DYN',
                illumosfbModuleData=hex(module),IlFbVersRec=hex(version),IlFbSetup=hex(setup),
                driver='illumosfb',vendor='illumos',module_version=[major,minor,patch],
                xf86version=xorg,xorg=[xorg//10000000,xorg//100000%100,xorg//1000%100,xorg%1000],
                abiversion=abi,video_abi=[abi>>16,abi&65535],abi_class=VIDEO,
                loaded=False)


def compare(row,header):
    # The server release and the standardized Video ABI are separate observations.
    xorg,abi,driver_class=header
    require(type(xorg) is int and type(abi) is int and type(driver_class) is str,
            'header types')
    require(row['abiversion']==abi and row['abi_class']==driver_class,'video ABI mismatch')
    return dict(elf_xf86version=row['xf86version'],header_XORG_VERSION_CURRENT=xorg,
                xorg_version_equal=row['xf86version']==xorg,video_abi_equal=True,
                runtime_compatibility='UNVERIFIED')
