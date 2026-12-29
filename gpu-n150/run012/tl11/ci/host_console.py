"""Recheck the console against OpenIndiana unix, genunix and gfx_private.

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
    makefile=Path('usr/src/uts/intel/vgatext/Makefile')
    original,staged=data['overlay'][str(makefile)]
    raw=(pair/'gate'/makefile).read_bytes()
    if not (sp.check_output(['git','-C',clean,'hash-object',makefile],text=True).strip()==
            original=='a5da63654f4df5982b5b9679b98efffd2dfc7cf2' and
            hashlib.sha256(raw).hexdigest()==staged):
        raise ValueError('vgatext Makefile receipt')
    assignments=[line for line in raw.decode().splitlines() if line.startswith('VGATEXT_FLAGS_yes = ')]
    if len(assignments)!=1:
        raise ValueError('private vgatext flags')
    private=assignments[0].split()[2:]
    if any(v not in ('-DNPE_VGATEXT_OWNER','-I$(UTSBASE)/i86pc') for v in private):
        raise ValueError('unknown private vgatext flags')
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
    flags.remove('-D_MACHDEP')
    for name in ('paired','stock'):
        paired=name=='paired'
        l=profile(tmp,name)
        # Match the UTS vgatext rule. gfx_private's own compiler command
        # includes i86pc unconditionally and masked a missing header in #2.
        inc=['-I'+str(u/'i86pc/io/gfx_private'),'-I'+str(u/'intel')]
        extra=['-fstack-protector-strong']
        if paired:
            inc.append('-I'+str(pair/'gate/usr/src/uts/common'))
            extra.extend(data['gate_cppflags'].split())
            extra.extend(v.replace('$(UTSBASE)',str(u)) for v in private)
        inc.append('-I'+str(u/'common'))
        obj=tmp/name/'console.o'
        deps=tmp/name/'console.d'
        sp.run(flags+inc+extra+['-MD','-MF',deps,'-c',(pair/'gate' if paired else clean)/source,
                               '-o',obj],check=True)
        header=str(u/'i86pc/sys/framebuffer.h')
        l.require((header in deps.read_text().split())==paired,name+' framebuffer include')
        tables={n:l.symbols(providers/n) for n in ('unix','genunix','gfx_private')}
        tables.update(vgatext=l.symbols(obj),npe=l.symbols(t/'npe.o'))
        hostgfx=l.symbols(tmp/'gfx.o')
        for entry in ('vgatext_npe_transfer','vgatext_npe_check3','vgatext_npe_service','vgatext_npe_session'):
            rows=tables['vgatext'].get(entry)
            l.require(l.old.strong_func(rows or set()) if paired else rows is None,
                      name+' '+entry+' definition')
        for label in ('A0','A1'):
            pci=l.symbols(tests/'gate'/label/'linuxkpi/uts/common/io/linuxkpi/src/lkpi_pci.o')
            bindings=l.console_bindings(tables,pci)
            l.require(bindings==l.console_bindings(dict(tables,gfx_private=hostgfx),pci),
                      name+' native and host framebuffer provider disagreement')
            print(label,name,'console imports resolved',len(bindings))
            if paired:
                missing=sorted(bindings)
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
