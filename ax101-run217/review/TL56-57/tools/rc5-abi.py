"""XARP ABI against the target gate. Compile layouts only. No kernel module."""
from pathlib import Path
import sys, hashlib, subprocess, tempfile, zipfile, re
kit=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(Path(sys.argv[2]).resolve()/'app'))
import priv
assert __debug__
texts={}
with zipfile.ZipFile(kit/'illumos-rc5.zip') as z:
    for row in (kit/'illumos-rc5.tsv').read_text().splitlines():
        mode,kind,h,p=row.split()
        b=z.read(p)
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h
        texts[Path(p).name]=b.decode(errors='replace')
    assert len(texts)==len(z.namelist())==36
def block(file,start,end):
    t=texts[file]
    i=t.index(start)
    return t[i:t.index(end,i)+len(end)]+'\n'
def define(file,name):
    return re.search(r'(?m)^#define\s+'+name+r'\s+.*$',texts[file])[0]+'\n'
src='#include <stdint.h>\n#include <stddef.h>\n#include <stdio.h>\n'
src+='typedef unsigned short ushort_t; typedef unsigned char uchar_t;\n'
src+=block('socket_impl.h','typedef uint16_t','sa_family_t;')
src+=block('socket_impl.h','#define\t_SS_MAXSIZE','\n};')
src+=block('if_dl.h','struct sockaddr_dl {','\n};')
src+=block('if_arp.h','struct xarpreq {','\n};')
src+=block('ioccom.h','#define\tIOCPARM_MASK','#ifdef\t__cplusplus').split('#ifdef')[0]
for f,n in [('sockio.h','SIOCGXARP'),('sockio.h','SIOCDXARP'),('socket.h','AF_INET'),('socket.h','AF_LINK')]:
    src+=define(f,n)
src+="""
_Static_assert(sizeof (struct xarpreq)==512,"size");
_Static_assert(offsetof(struct xarpreq,xarp_flags)==508,"flags");
_Static_assert(offsetof(struct xarpreq,xarp_ha.sdl_data)==264,"dl");
_Static_assert((uint32_t)SIOCGXARP==0xc00069a7U,"get");
_Static_assert((uint32_t)SIOCDXARP==0x800069a8U,"delete");
int main(void) {
    struct xarpreq r={0};
    r.xarp_pa.ss_family=AF_INET;
    unsigned char *pa=(unsigned char*)&r.xarp_pa;
    pa[4]=192; pa[5]=0; pa[6]=2; pa[7]=1;
    r.xarp_ha.sdl_family=AF_LINK;
    r.xarp_ha.sdl_nlen=4;
    __builtin_memcpy(r.xarp_ha.sdl_data,"iwx0",4);
    return fwrite(&r,1,sizeof r,stdout)!=sizeof r;
}
"""
with tempfile.TemporaryDirectory() as d:
    name=Path(d)/'layout'
    subprocess.run(['cc','-std=c11','-Werror','-Wall','-O1','-x','c','-','-o',name],input=src.encode(),check=True)
    assert subprocess.check_output([name])==priv.xarp_request('192.0.2.1')
print('RC5_XARP_LAYOUT=PASS target gate declarations, host amd64, 36 blob IDs, 512 bytes, flags, name, two ioctl numbers. No Solaris ioctl executed.')
