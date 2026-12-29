# SPDX-License-Identifier: MIT
"""Recreate ROTFB #12 from two source trees. Never load the resulting DDX."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import re
import subprocess as sp
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
RELEASE='xorg-server-1.19.7'
TARBALL='7112f7128a4f5b06ceb8bba1bdc5e5c9e0fae682a42d35218bc12ba693f4c80c'
sys.path.insert(0,str(HERE))
import module12
STOCK=module12.STOCK
DDX='src/illumosfb_driver.c'
C893={'fbio.h':'8f5ebeb920b85ab7c9d69d183266f05a68416947c6c455be9a100ee8ef6e75f3',
      'kd.h':'83463dd1afbbd883a2610105fa1e7187762657bea61ac21713eaea779272c0a3',
      'visual_io.h':'e1517ce7ebac123ad6b6b6d887af9e806a5d4c133033c73881cbc201a9cf02f5'}


def require(ok,where):
    if not ok:
        raise ValueError(where)


def checked(path,value):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024*1024,
            'regular input '+path.name)
    data=path.read_bytes()
    require(hashlib.sha256(data).hexdigest()==value,'input hash '+path.name)
    return data


def write(root,rel,data):
    target=root/rel
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:
        f.write(data)


def stage(build12,base,out):
    inputs={}
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        digest,key=line.split('  ')
        label,rel=key.split('/',1)
        require(key not in inputs and not rel.startswith('/') and '..' not in Path(rel).parts,
                'input name')
        inputs[key]=checked({'build12':build12,'base':base}[label]/rel,digest)
    require(len(inputs)==15,'source manifest')
    out.mkdir()
    for key,data in inputs.items():
        if key.startswith('base/'):
            write(out,key[5:],data)
    def apply(*args):
        return sp.run(['git','apply','--no-index','--binary',*args,'-'],input=patch,cwd=out,check=True)
    for name in ('clean-reimplementation','metadata-flag'):
        patch=inputs['build12/rotfb-ddx/patches/rotfb-ddx-'+name+'.patch']
        apply('--check')
        apply()
        apply('--reverse','--check')
    source=(out/DDX).read_bytes()
    require(source==inputs['build12/rotfb-ddx/'+DDX],'patched source drift')
    print('15 pinned inputs, 2 patches, ROTFB source',hashlib.sha256(source).hexdigest())


def stock(path):
    row=module12.decode(checked(path,STOCK))
    print(json.dumps(row,sort_keys=True))
    return row


def host(build12,base,tarball,gate,x11,stock_elf=None):
    checked(tarball,TARBALL)
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        source=work/'ddx'
        stage(build12,base,source)
        with tarfile.open(tarball,'r:bz2') as tf:
            for item in tf:
                path=Path(item.name)
                if item.isfile() and (item.name.endswith('.h') or
                     path.name in ('xorg-server.h.in','configure.ac','shrot32pack_270.c')):
                    require(path.parts[0]==RELEASE and '..' not in path.parts,'Xorg archive')
                    write(work,path,tf.extractfile(item).read())
        x=work/RELEASE
        config=(x/'configure.ac').read_text()
        match=re.search(r'^AC_INIT\(\[xorg-server\], (\d+)\.(\d+)\.(\d+),',config,re.M)
        require(match and match.groups()==('1','19','7'),'Xorg upstream release')
        major,minor,revision=map(int,match.groups())
        number=major*10000000+minor*100000+revision*1000
        template=(x/'include/xorg-server.h.in').read_text()
        require(template.count('#undef XORG_VERSION_CURRENT')==1,'server header template')
        require('shadowUpdateRotate32_270' in (x/'miext/shadow/shrot32pack_270.c').read_text(),
                'rotation helper')
        for name,value in C893.items():
            write(work,'sys/'+name,checked(gate/'usr/src/uts/common/sys'/name,value))
        # Only Linux syntax checking uses this temporary type adaptation.
        write(work,'host.h',b'#include <sys/param.h>\n#include <stdint.h>\n'
              b'typedef unsigned char uchar_t; typedef unsigned short ushort_t;\n'
              b'typedef unsigned int uint_t; typedef unsigned long ulong_t;\n')
        server=work/'xorg-server.h'
        def version(n):
            server.write_text(template.replace('#undef XORG_VERSION_CURRENT',
                                               '#define XORG_VERSION_CURRENT '+str(n)))
        version(number)
        cc=['gcc','-std=gnu11','-m64','-Werror','-D_GNU_SOURCE','-D_DEFAULT_SOURCE',
            '-include',str(work/'host.h'),'-I'+str(work),'-I'+str(x11),'-I'+str(x11/'pixman-1')]
        for sub in ('include hw/xfree86/common hw/xfree86/os-support hw/xfree86/parser '
                    'hw/xfree86/modes hw/xfree86/ddc hw/xfree86/i2c hw/xfree86/ramdac '
                    'hw/xfree86/dri2 fb mi Xext Xi xkb composite damageext dri3 glamor '
                    'miext/shadow miext/damage randr render').split():
            cc.append('-I'+str(x/sub))
        sp.run([*cc,'-fsyntax-only',source/DDX],check=True)
        sp.run([*cc,HERE/'probe.c','-o',work/'probe'],check=True)
        log=sp.check_output([work/'probe'],text=True).strip()
        print(log)
        if stock_elf is not None:
            result=module12.compare(stock(stock_elf),json.loads(log.splitlines()[-1]))
            print(json.dumps(result,sort_keys=True))
        def reject(message):
            result=sp.run([*cc,'-fsyntax-only',HERE/'probe.c'],capture_output=True)
            require(result.returncode!=0 and message in result.stderr,'wrong SDK accepted')
        version(number+1000)
        reject(b'Xorg 1.19.7 required')
        version(number)
        with server.open('a') as f:
            f.write('\n#include "xf86Module.h"\n#undef ABI_VIDEODRV_VERSION\n'
                    '#define ABI_VIDEODRV_VERSION SET_ABI_VERSION(25,2)\n')
        reject(b'Xorg video ABI 23.0 required')
        print('Two incompatible SDK controls refused. Linux syntax check, no DDX loaded.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest='mode',required=True)
    for func,args in ((stage,'build12 base out'),(host,'build12 base tarball gate x11'),(stock,'path')):
        p=modes.add_parser(func.__name__)
        for arg in args.split():
            p.add_argument(arg,type=Path)
        if func==host:
            p.add_argument('--stock-elf',type=Path)
        p.set_defaults(handler=func)
    args=vars(parser.parse_args())
    args.pop('mode')
    args.pop('handler')(**args)
