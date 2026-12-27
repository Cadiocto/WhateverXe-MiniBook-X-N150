"""Recheck the TL11 console against a captured OpenIndiana unix and genunix.

Run on Linux with: CLEAN_C893 PAIRED_INPUTS TESTS NATIVE_PROVIDER_DIR
Use the paired output of native/prepare.py and the tests/ from integrate.sh.
No executable is linked from the mixed objects. Native CI checks the final
kernel modules separately with both of their actual target SDKs.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import shutil
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'ci'))


def profile(tmp,name):
    directory=tmp/name
    directory.mkdir()
    module=directory/'linkage.py'
    shutil.copyfile(HERE/'linkage.py',module)
    (directory/'profile.txt').write_text(name+'\n')
    spec=importlib.util.spec_from_file_location('linkage_'+name,module)
    result=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def verify(clean,pair,tests,providers,tmp):
    data=json.loads((pair/'profile.json').read_text())
    if data['profile']!='paired' or not data['gate_files_checked']:
        raise ValueError('full paired profile required')
    source=Path('usr/src/uts/intel/io/vgatext/vgatext.c')
    original,staged=data['overlay'][str(source)]
    if not (sp.check_output(['git','-C',clean,'hash-object',source],text=True).strip()==
            original=='b18a3707176034e42837f041bd0702fdf3ac3a65' and
            hashlib.sha256((pair/'gate'/source).read_bytes()).hexdigest()==staged):
        raise ValueError('vgatext source receipt')
    u=clean/'usr/src/uts'
    t=tests/'gate/retire'
    flags=['gcc','-Werror','-Winline','-O2','-fno-pie','-m64','-mcmodel=kernel',
           '-finline','-fno-inline-functions','-fno-inline-small-functions',
           '-fno-inline-functions-called-once','-fno-ipa-cp','-fno-ipa-icf',
           '-fno-strict-aliasing','-fno-unit-at-a-time','-fno-optimize-sibling-calls',
           '-fno-reorder-functions','-fno-reorder-blocks-and-partition',
           '-fno-aggressive-loop-optimizations','--param=max-inline-insns-single=450',
           '-fno-shrink-wrap','-mindirect-branch=thunk-extern','-mindirect-branch-register',
           '-fno-asynchronous-unwind-tables','-mno-red-zone','-mno-mmx','-mno-sse',
           '-std=gnu99','-ffreestanding','-fno-builtin','-nostdinc','-Ulinux',
           '-U__linux__','-U__linux','-D_KERNEL','-D_MACHDEP','-D_DDI_STRICT',
           '-D__illumos__','-D__sun','-D__SVR4','-D_ASM_INLINES','-D_SYSCALL32',
           '-D_SYSCALL32_IMPL','-D_ELF64','-I'+str(t/'generated')]
    headers=['-I'+str(u/p) for p in ('intel','common','i86pc','../common','../include',
                                      'i86pc/io/gfx_private')]
    sp.run(flags+headers+['-c',u/'i86pc/io/gfx_private/gfxp_fb.c','-o',tmp/'gfx.o'],check=True)
    for name in ('paired','stock'):
        paired=name=='paired'
        l=profile(tmp,name)
        extra=[]
        if paired:
            extra=data['gate_cppflags'].split()+['-DNPE_VGATEXT_OWNER']
            extra+=['-I'+str(pair/'gate/usr/src/uts'/p) for p in ('common','i86pc')]
        obj=tmp/name/'console.o'
        sp.run(flags+extra+headers+['-c',(pair/'gate' if paired else clean)/source,'-o',obj],check=True)
        tables={n:l.symbols(providers/n) for n in ('unix','genunix')}
        tables.update(vgatext=l.symbols(obj),gfx_private=l.symbols(tmp/'gfx.o'),
                      npe=l.symbols(t/'npe.o'))
        rows=tables['vgatext'].get('vgatext_npe_transfer')
        l.require(l.old.strong_func(rows or set()) if paired else rows is None,
                  name+' transfer definition')
        for label in ('A0','A1'):
            pci=l.symbols(tests/'gate'/label/'linuxkpi/uts/common/io/linuxkpi/src/lkpi_pci.o')
            bindings=l.console_bindings(tables,pci)
            print(label,name,'console imports resolved',len(bindings))
            if paired:
                missing=['gfxp_fb_attach','fb_info','npe_display_isolate','lkpi_npe_prepare',
                         'lkpi_npe_cancel','lkpi_npe_accept','ndi_devi_tryenter']
                for sym in missing:
                    copies={k:{n:v for n,v in table.items() if k=='vgatext' or n!=sym}
                            for k,table in tables.items()}
                    try:
                        l.console_bindings(copies,{n:v for n,v in pci.items() if n!=sym})
                    except ValueError:
                        continue
                    raise RuntimeError('missing symbol accepted '+sym)
                print(label,len(missing),'omitted provider controls passed')
    print('Partial symbols only, native modules and GPU execution not evaluated.')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        verify(*(Path(x).resolve() for x in sys.argv[1:]),Path(tmp))
