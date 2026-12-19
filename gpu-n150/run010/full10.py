"""Full, independent, byte-exact XKM series. Do not ignore padding."""
from pathlib import Path
import hashlib, json, os, re, subprocess as sp, sys
HERE=Path(__file__).resolve().parent
RULES={'base':'16337bbd2a094b2a46304f36f9e36c528d1822fb973febdca59b9c90139d40fd',
       'evdev':'69d898495807ea535fdcf34f55903e364aebb1279b8c1b9eddbc600a8c82dbd9'}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(ok,msg):
    if not ok: raise ValueError(msg)


def validate(out,label):
    paths=[out/('r10-%s-%d.xkm'%(label,i)) for i in range(4)]
    raw=paths[0].read_bytes()
    check(len(raw)>10000 and all(p.read_bytes()==raw for p in paths),'XKM unequal '+label)
    text=(out/('r10-'+label+'.xkb')).read_text()
    for word in ('xkb_keycodes','xkb_types','xkb_compatibility "complete"','interpret ',
                 'xkb_symbols','xkb_geometry','<AC01> = 38;', 'Cyrillic_ef','Cyrillic_EF'):
        check(word in text,word)
    check(re.search(r'key <AC01>\s*\{[^}]*\[\s*a,\s*A\s*\][^}]*Cyrillic_ef',text),'AC01')
    return dict(bytes=len(raw),sha256=sha(paths[0]),map=sha(out/('r10-'+label+'.xkb')))


def series(compiler,root,out,label,env):
    check({n:sha(root/'rules'/n) for n in RULES}==RULES,'rule bytes')
    for i in range(4):
        dest=out/('r10-%s-%d.xkm'%(label,i))
        sp.run([compiler,'-w','0','-I','-I'+str(root),'-xkm',HERE/'full10.xkb',dest],
               check=True,env=env,timeout=30)
    sp.run([compiler,'-w','0','-xkb',dest,out/('r10-'+label+'.xkb')],check=True,env=env,timeout=30)
    return validate(out,label)


def pair(out):
    a,b=[validate(out,k) for k in ('full','moved')]
    check(a==b and (out/'r10-full-0.xkm').read_bytes()==(out/'r10-moved-0.xkm').read_bytes(),
          'moved full map')
    return a


if __name__=='__main__':
    compiler,root,out=map(lambda s:Path(s).resolve(),sys.argv[1:])
    out.mkdir(exist_ok=True)
    for label in ('full','moved'):
        series(compiler,root,out,label,dict(PATH='/usr/bin:/bin',LC_ALL='C'))
    print(json.dumps(pair(out),indent=2))
