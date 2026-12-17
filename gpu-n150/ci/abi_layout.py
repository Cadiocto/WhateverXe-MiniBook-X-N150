"""Compare static layout constants in two relocatable objects, without loading them."""
from pathlib import Path
import os
import struct
import shutil
import subprocess as sp
import sys

# Public fields from ddi-sys at the Cargo.lock pin. Keep kernel C names.
FIELDS={
 'struct dev_ops':'devo_rev devo_refcnt devo_getinfo devo_identify devo_probe devo_attach devo_detach devo_reset devo_cb_ops devo_bus_ops devo_power devo_quiesce',
 'struct cb_ops':'cb_open cb_close cb_strategy cb_print cb_dump cb_read cb_write cb_ioctl cb_devmap cb_mmap cb_segmap cb_chpoll cb_prop_op cb_str cb_flag cb_rev cb_aread cb_awrite',
 'struct modldrv':'drv_modops drv_linkinfo drv_dev_ops',
 'struct modlinkage':'ml_rev ml_linkage',
 'ddi_dma_attr_t':'dma_attr_version dma_attr_addr_lo dma_attr_addr_hi dma_attr_count_max dma_attr_align dma_attr_burstsizes dma_attr_minxfer dma_attr_maxxfer dma_attr_seg dma_attr_sgllen dma_attr_granular dma_attr_flags',
 'ddi_device_acc_attr_t':'devacc_attr_version devacc_attr_endian_flags devacc_attr_dataorder devacc_attr_access',
 'kmutex_t':'',
 'struct iovec':'iov_base iov_len',
 'struct uio':'uio_iov uio_iovcnt uio_loffset uio_segflg uio_fmode uio_extflg uio_llimit uio_resid'
}


def entries():
    yield ('pointer','sizeof(void *)','size_of::<*const u8>()')
    yield ('uintptr_t','sizeof(uintptr_t)','size_of::<usize>()')
    for ct,fields in FIELDS.items():
        rt='ddi_sys::uio::uio' if ct=='struct uio' else 'ddi_sys::'+ct.split()[-1]
        yield (ct+'.size','sizeof('+ct+')','size_of::<'+rt+'>()')
        yield (ct+'.align','_Alignof('+ct+')','align_of::<'+rt+'>()')
        for f in fields.split():
            yield (ct+'.'+f,'__builtin_offsetof('+ct+','+f+')','offset_of!('+rt+','+f+')')


def values(obj,n):
    b=Path(obj).read_bytes()
    if b[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<HH',b,16)!=(1,62):
        raise ValueError('Expected ELF64 LE AMD64 ET_REL')
    table=struct.unpack_from('<Q',b,40)[0]
    width,count,names=struct.unpack_from('<HHH',b,58)
    def section(i):
        name,_,_,_,pos,size=struct.unpack_from('<IIQQQQ',b,table+i*width)
        return name,b[pos:pos+size]
    strings=section(names)[1]
    matches=[data for idx,data in map(section,range(count)) if strings[idx:].split(b'\0',1)[0]==b'.gpu_abi']
    if len(matches)!=1:
        raise ValueError('Missing or ambiguous layout table')
    return struct.unpack('<'+str(n)+'Q',matches[0])


def main():
    report=Path(sys.argv[1])
    scratch=Path(sys.argv[2])
    names,c,rs=zip(*entries())
    (report/'probe.c').write_text('''#include <sys/types.h>
#include <sys/conf.h>
#include <sys/ddi.h>
#include <sys/sunddi.h>
#include <sys/modctl.h>
#include <sys/uio.h>
const unsigned long long table[] __attribute__((section(".gpu_abi"),used)) = {
'''+',\n'.join(c)+'\n};\n')
    (report/'probe.rs').write_text('''#![no_std]
extern crate ddi_sys;
use core::mem::{align_of,offset_of,size_of};
#[used]
#[unsafe(link_section = ".gpu_abi")]
static TABLE: [usize; '''+str(len(names))+'] = [\n'+',\n'.join(rs)+'\n];\n')
    def run(*cmd):
        print(' '.join(map(str,cmd)),flush=True)
        sp.run(cmd,check=True)
    cc=scratch/'c.o'
    rust=scratch/'rust.o'
    run(os.environ['CC'],'-m64','-D_KERNEL','-D_SYSCALL32','-D__EXTENSIONS__','-std=gnu11',
        '-ffreestanding','-mcmodel=kernel','-mno-red-zone','-fno-pie','-fno-pic','-mno-80387',
        '-mno-mmx','-mno-sse','-mno-sse2','-mno-avx','-nostdinc','-I'+os.environ['SYSINC'],
        '-MD','-MF',report/'probe.d','-c',report/'probe.c','-o',cc)
    # A standalone cargo package permits build-std to supply core and
    # compiler_builtins with the same custom target and pinned source.
    probe=scratch/'ddi-probe'
    probe.mkdir()
    shutil.copy(report/'probe.rs',probe)
    ddi=scratch/'vendor/ddi-sys-0.0.1'
    if not (ddi/'src/lib.rs').is_file():
        raise FileNotFoundError(str(ddi))
    manifest=probe/'Cargo.toml'
    manifest.write_text(f'''[package]
name = "gpu_ddi_layout"
version = "0.0.1"
edition = "2024"
[lib]
path = "probe.rs"
[dependencies]
ddi-sys = {{ path = "{ddi}" }}
[profile.release]
panic = "abort"
codegen-units = 1
[workspace]
''')
    shutil.copy(manifest,report/'probe.toml')
    target=Path('usr/src/tools/targets/x86_64-illumos-kmod.json').absolute()
    os.environ['CARGO_TARGET_DIR']=str(probe/'target')
    tool='+'+os.environ['RUST_TOOLCHAIN']
    run('cargo',tool,'generate-lockfile','--offline','--manifest-path',manifest)
    shutil.copy(probe/'Cargo.lock',report/'probe.lock')
    run('cargo',tool,'rustc','--offline','--locked','--release','--manifest-path',manifest,
        '--target',target,'-Zjson-target-spec','-Zbuild-std=core,alloc',
        '-Zbuild-std-features=compiler-builtins-mem','--lib','--','--emit=obj')
    objects=list((probe/'target/x86_64-illumos-kmod/release/deps').glob('gpu_ddi_layout*.o'))
    if len(objects)!=1:
        raise RuntimeError('Unexpected DDI objects: '+str(objects))
    expected=values(cc,len(names))
    for i,lib in enumerate(objects):
        actual=values(lib,len(names))
        with (report/('ddi-abi-'+str(i)+'.tsv')).open('w') as f:
            print('item','gcc','rust','match',sep='\t',file=f)
            for name,a,b in zip(names,expected,actual):
                print(name,a,b,a==b,sep='\t',file=f)
        if expected!=actual:
            raise RuntimeError('C/Rust kernel layout mismatch')
        print('Matched layout items',len(names),lib)


if __name__=='__main__':
    main()
