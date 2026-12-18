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


def exercise(lines,env=None):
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
               input=code,text=True,check=True,env=env)
        output=sp.check_output([path],text=True,env=env)
    records=[]
    for line in output.splitlines():
        rc,value,*results=map(int,line.split())
        records.append(dict(rc=rc,value=value,wrong=[n for n,actual in zip(TARGETS,results)
                       if actual!=(rc==0 and value==1)]))
    return records


def fixed_lines():
    return '\n'.join('    bufmgr_gem->'+n+' = (ret == 0 && *gp.value > 0);' for n in TARGETS)


def adapt(text):
    """SunOS private tree only, checked before either CMake target sees it."""
    import re
    orig=section(text)
    new=orig
    for n,line in zip(TARGETS,fixed_lines().splitlines()):
        new,count=re.subn('^    bufmgr_gem->'+n+r' = [^;]+;$',line,new,flags=re.M)
        require(count==1,'capability assignment '+n)
    require(new.count('    if (!ret)\n        exec2 = true;')==1,'execbuf flag')
    new=new.replace('    if (!ret)\n        exec2 = true;',
                    '    exec2 = (ret == 0 && *gp.value > 0);')
    text=text.replace(orig,new)
    start=text.index('    gp.value = &tmp;',text.index('mos_bufmgr_gem_init_i915(int fd'))
    end=text.index('    struct drm_i915_gem_context_param context_param;',start)
    queries=text[start:end]
    require(queries.count('    gp.param = I915_PARAM_')==15,'GETPARAM inventory')
    replacement=queries.replace('    gp.param = I915_PARAM_', '    tmp = 0;\n    gp.param = I915_PARAM_')
    text=text[:start]+replacement+text[end:]
    # The ADL-N kernel rejects this extension before inspecting the index.
    # Preserve the pre-existing non-target fallback. On 46D4 the short
    # circuit avoids both reading and modifying the shared capability bit.
    for old,new in [('    static bool support_pat_index = true;',
                     '    static bool support_pat_index = true;\n'
                     '    const bool try_pat = bufmgr_gem->pci_device != 0x46d4 && support_pat_index;'),
                    ('    if (!support_pat_index)','    if (!try_pat)'),
                    ('if (support_pat_index && alloc->ext.pat_index != PAT_INDEX_INVALID)',
                     'if (try_pat && alloc->ext.pat_index != PAT_INDEX_INVALID)')]:
        require(text.count(old)==1,'PAT gate')
        text=text.replace(old,new)
    return text


def apply(root,edit,log,env):
    data=raw(root)
    fixed=adapt(data)
    before=exercise(section(data),env)
    after=exercise(section(fixed),env)
    require(sum(len(r['wrong']) for r in before)==5 and not any(r['wrong'] for r in after),
            'capability truth table')
    edit(root/M,[(data,fixed)],log)
    return dict(original=KEY,sha256=hashlib.sha256((root/M).read_bytes()).hexdigest(),
                before=before,after=after,probes=36,resets=15,pat_46d4=False)


if __name__=='__main__':
    print(json.dumps(exercise(section(raw(Path(sys.argv[1])))),indent=2))
