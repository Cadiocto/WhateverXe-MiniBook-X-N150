"""Audit the private Intel buffer manager. The stand-in has no system interaction."""
from pathlib import Path
import hashlib,json,subprocess as sp,sys,tempfile
from chain9 import KEY,M,require
TARGETS=('has_bsd','has_bsd2','has_blt','has_relaxed_fencing','has_wait_timeout',
         'has_llc','has_vebox','has_ext_mmap','has_fence_reg')


def raw(src):
    f=src/M
    require(hashlib.sha256(f.read_bytes()).hexdigest()==KEY,'unreviewed MOS')
    return f.read_text()


def section(text):
    start=text.index('    gp.param = I915_PARAM_HAS_EXECBUF2;',text.index('mos_bufmgr_gem_init_i915(int fd'))
    end=text.index('    gp.param = I915_PARAM_HAS_EXEC_SOFTPIN;',start)
    return text[start:end]


def logic(lines):
    chosen=[s.strip() for s in lines.splitlines() if
            any('bufmgr_gem->'+k+' =' in s for k in TARGETS)]
    require(len(chosen)==len(TARGETS),'capability count')
    return '\n'.join(chosen)


def exercise(lines):
    # Compile only the assignments. Never copy a real call into this process.
    code='''#include <cstdio>
struct State { int '''+', '.join(TARGETS)+'''; };
int main(){
    struct Param {int *value;};
    State state={}, *bufmgr_gem=&state;
    for(int ret=-1;ret<=0;++ret) for (int v=0;v<=1;++v) {
        Param gp={&v};
'''+logic(lines)+'''
        std::printf("%d %d",ret,v);
'''+''.join('        std::printf(" %d",state.'+n+');\n' for n in TARGETS)+'''
        std::puts("");
    }
}
'''
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe'
        sp.run(['g++','-std=c++17','-Wall','-Werror','-x','c++','-o',path,'-'],
               input=code,text=True,check=True)
        output=sp.check_output([path],text=True)
    records=[]
    for line in output.splitlines():
        rc,value,*results=map(int,line.split())
        records.append(dict(rc=rc,value=value,wrong=[n for n,actual in zip(TARGETS,results)
                       if actual!=(rc==0 and value==1)]))
    return records


if __name__=='__main__':
    print(json.dumps(exercise(section(raw(Path(sys.argv[1])))),indent=2))
