"""Cross-check full GmmLib source and object paths independently of build.py."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shlex
import sys

HERE=Path(__file__).resolve().parent
BASE=Path('/var/tmp/oi-gpu.native/components')
BUILD=BASE/'gmm-build'
SRC=BASE/'gmm'


def require(valid,message):
    if not valid:
        raise ValueError(message)


def verify(rows,link,units):
    require(len(rows)==len(set(units))==42,'unit count')
    result={}
    for row in rows:
        path=Path(row['file']).relative_to(SRC)
        name=str(path)
        require(name in units and name not in result,'source identity')
        command=shlex.split(row['command'])
        require(command.count('-c')==command.count('-o')==1 and
                Path(command[command.index('-c')+1])==SRC/path,'compile input')
        dest=command[command.index('-o')+1]
        require(not Path(dest).is_absolute() and '..' not in Path(dest).parts and
                Path(dest).name==path.name+'.o' and
                Path(row['directory'])==BUILD/'Source/GmmLib' and
                Path(row['directory'])/dest==BUILD/row['output'],'compile output')
        result[name]=dest
    tokens=shlex.split(link)
    linked=[t for t in tokens if t.endswith('.o')]
    require(len(set(result.values()))==42 and Counter(linked)==Counter(result.values())
            and '-shared' in tokens and 'libigdgmm.so.12' in tokens[tokens.index('-o')+1],
            'GmmLib link set')
    return dict(sorted(result.items()))


def audit(ev):
    units=json.loads((HERE.parent/'evidence/run007/gmm-linux.json').read_text())['units']
    rows=json.loads((ev/'gmm-compile.json').read_text())
    link=(ev/'gmm-link.txt').read_text()
    objects=verify(rows,link,units)
    path='Source/Common/AssertTracer/AssertTracer.cpp'
    digest=lambda file:hashlib.sha256((ev/file).read_bytes()).hexdigest()
    failures=[]
    variants=[
        ('one source omitted',rows[1:],link),
        ('duplicate compile',rows[1:]+[rows[-1]],link),
        ('wrong input path',[dict(rows[0],file=str(SRC/'Other/AssertTracer.cpp'))]+rows[1:],link),
        ('wrong output path',[dict(rows[0],output='Other/AssertTracer.cpp.o')]+rows[1:],link),
        ('missing AssertTracer',rows,link.replace(objects[path],'')),
        ('other object same name',rows,link.replace(objects[path],'other/AssertTracer.cpp.o')),
        ('extra link input',rows,link+' '+objects[path])]
    for name,r,l in variants:
        try:
            verify(r,l,units)
        except ValueError:
            failures.append(name)
        else:
            raise ValueError('negative control accepted '+name)
    return dict(sources=len(rows),compile_sha256=digest('gmm-compile.json'),
                link_sha256=digest('gmm-link.txt'),assert_tracer=objects[path],
                rejected=failures,objects=objects)


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
