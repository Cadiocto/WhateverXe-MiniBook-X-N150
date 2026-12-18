"""Audit each GCC diagnostic and adapt the pinned private build for SunOS."""
from pathlib import Path
from collections import Counter
import re, json, hashlib, sys

CALL='util_format_signed_fetch_texel_rgtc('
MUL='inst->src[1].d <= UINT16_MAX'
TARGETS={'util/u_math.h','intel/compiler/brw/brw_lower_integer_multiplication.cpp',
         'intel/compiler/elk/elk_fs.cpp','util/format/u_format_rgtc.c','util/format/u_format_latc.c'}


def transform(name,s):
    if name not in TARGETS:
        raise ValueError(name)
    if name.endswith('.cpp'):
        if s.count(MUL)!=1:
            raise ValueError(name+' range')
        return s.replace(MUL,MUL.replace('UINT16_MAX','static_cast<int>(UINT16_MAX)'))
    if name.endswith('u_math.h'):
        line='return x >= 0 && x <= UINT16_MAX;'
        if s.count(line)!=1:
            raise ValueError('util_is_uint16')
        return s.replace(line,line.replace('UINT16_MAX','(int)UINT16_MAX'))
    lines=s.splitlines(keepends=True)
    count=0
    for i,line in enumerate(lines):
        if CALL not in line:
            continue
        left,right=line.split(CALL)
        args=right.split(', ')
        if (len(args)!=6 or args[0]!='0' or args[2:4]!=['i','j'] or
            not re.fullmatch(r'(?:\((?:const )?int8_t \*\))?src(?: \+ 8)?',args[1]) or
            not re.fullmatch(r'(?:&tmp_[rg]|(?:\(int8_t \*\))?dst(?: \+ 1)?)',args[4])):
            raise ValueError(name+' call')
        # Preserve strides and both offsets. Only the API byte views change.
        args[1]='(const signed char *)('+args[1]+')'
        args[4]='(signed char *)('+args[4]+')'
        lines[i]=left+CALL+', '.join(args)
        count+=1
    if count!=(9 if 'rgtc' in name else 6):
        raise ValueError(name+' count')
    return ''.join(lines)


def apply(src,stream,edit):
    for name in sorted(TARGETS):
        p=src/'src'/name
        old=p.read_text()
        edit(p,[(old,transform(name,old))],stream)


def diagnostics(log):
    rows=[]
    for line in log.splitlines():
        if 'warning: ' not in line:continue
        m=re.fullmatch(r'(.+?):(\d+):(\d+): warning: (.*?) \[(-W[^\]]+)\]',line)
        if not m:
            raise ValueError('unclassified '+line[:160])
        file,row,col,reason,code=m.groups()
        rows.append((file.removeprefix('../mesa-26.2.7/src/'),int(row),int(col),code,reason))
    counts=Counter(rows)
    return dict(total=len(rows),groups=dict(sorted(Counter(r[3] for r in rows).items())),
                sites=[[*key,n] for key,n in sorted(counts.items())])


def reference(src,ev):
    report=diagnostics((ev/'r8-mesa.log').read_text())
    assert report['total']==221
    paths=[str(p.relative_to(src/'src')) for p in (src/'src').rglob('*') if p.is_file()]
    files={}
    for rel,n,col,code,reason,count in report['sites']:
        assert rel in paths
        p=src/'src'/rel
        files[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
    report['source_sha256']=files
    return report


if __name__=='__main__':
    print(json.dumps(reference(*map(Path,sys.argv[1:])),indent=2))
