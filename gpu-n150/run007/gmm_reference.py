"""Non-installing GNU/Linux build of the pinned UMD list. Independent of OI CMake."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import platform
import re
import subprocess as sp
import sys
import tempfile

REV = '6ea2f1d66b7904ce004d940a5ed157e485066a52'
TREE = '5aaac07540a4fd45488f8283e6287fbc0b335013'


def build(source, tmp):
    def output(*args):
        return sp.check_output(args,cwd=source,text=True).strip()

    if (platform.system()!='Linux' or output('git','rev-parse','HEAD')!=REV or
            output('git','rev-parse','HEAD^{tree}')!=TREE or
            output('git','status','--porcelain','--ignored')):
        raise ValueError('clean pinned Linux checkout required')
    cmake = (source/'Source/GmmLib/CMakeLists.txt').read_text()
    block = cmake.split('set(SOURCES_',1)[1].split('source_group(',1)[0]
    units = [s.replace('${BS_DIR_COMMON}','Source/Common').replace('${BS_DIR_GMMLIB}','Source/GmmLib')
             for s in block.split() if s.endswith(('.c','.cpp'))]
    if len(set(units))!=len(units) or not all((source/s).is_file() for s in units):
        raise ValueError('UMD source list')
    includes = ['Source/GmmLib/'+d for d in
                ('','Utility/GmmLog','inc','Utility','GlobalInfo','Texture','Resource','Platform')]
    includes += ['Source/util','Source/inc','Source/inc/common','Source/inc/umKmInc']
    defs = ('_ATL_NO_WIN_SUPPORT SMALL_POOL_ALLOC __GMM __GFX_MACRO_C__ UNUSED_ISTDLIB_MT '
            '__UMD GMM_UNIFY_DAF_API ISTDLIB_UMD GMM_UNIFIED_LIB GMM_LIB_DLL GMM_LIB_DLL_EXPORTS '
            '_X64 NDEBUG USE_MMX USE_SSE USE_SSE2 USE_SSE3 USE_SSSE3').split()
    flags = ('-m64 -fPIC -O2 -ffile-prefix-map='+str(source)+'=. -msse4.2 -mpopcnt '
             '-fno-strict-aliasing -fstack-protector -fvisibility=hidden -pthread -Wall '
             '-Werror=format-security -Werror=address -Werror=return-type -Wno-unknown-pragmas').split()
    flags += ['-I'+d for d in includes]+['-D'+d for d in defs]
    print('GNU/Linux only',REV,TREE,output('g++','-dumpfullversion'),flush=True)
    print('flags',*flags,flush=True)

    def compile_unit(unit):
        dest = tmp/(Path(unit).name+'.o')
        tool = ['gcc','-std=gnu11'] if unit.endswith('.c') else [
            'g++','-std=c++11','-fno-rtti','-fexceptions','-fcheck-new',
            '-Werror=non-virtual-dtor','-fvisibility-inlines-hidden']
        sp.run([*tool,*flags,'-c',unit,'-o',dest],cwd=source,check=True)
        return dest

    with ThreadPoolExecutor(3) as pool:
        objects = list(pool.map(compile_unit,units))
    lib = tmp/'libigdgmm.so.12'
    sp.run(['g++','-m64','-shared','-Wl,-z,defs,-soname,'+lib.name,*objects,'-pthread','-o',lib],
           check=True)
    symbols = output('nm','-D','--defined-only',lib)
    dynamic = output('readelf','-d',lib)
    for symbol in ('InitializeGmm','GmmAdapterDestroy'):
        if not re.search(r'\b'+symbol+r'$',symbols,re.M):
            raise ValueError(symbol)
    if '[libigdgmm.so.12]' not in dynamic:
        raise ValueError('SONAME')
    print(*units,sep='\n')
    print(*[s.strip() for s in dynamic.splitlines() if 'NEEDED' in s or 'SONAME' in s],sep='\n')
    print('PASS',len(objects),'translation units',hashlib.sha256(lib.read_bytes()).hexdigest(),
          'InitializeGmm GmmAdapterDestroy runtime NOT TESTED')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        build(Path(sys.argv[1]).resolve(), Path(work))
