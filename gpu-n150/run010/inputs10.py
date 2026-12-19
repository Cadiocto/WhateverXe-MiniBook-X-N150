"""Private virtual DDXs and generated XKB rules. No packages installed."""
import hashlib, io, json, re, subprocess as sp, sys, tarfile, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run008'))
import inputs

URL='https://www.x.org/releases/individual/'
PINS={
    'xf86-video-dummy-0.4.1':('driver/','351920a7fd0f759a3ac972a5999b3ffed46f07fb52a99f319bfb5b6a59d3dfaf'),
    'xf86-input-void-1.4.2':('driver/','a211d8e21ce0e2ed8af5b8a2e8d4409d70c9c7e5ee528f5e6002ad279bf07885'),
    'xkeyboard-config-2.44':('data/xkeyboard-config/','54d2c33eeebb031d48fa590c543e54c9bcbd0f00386ebc6489b2f47a0da4342a')}
XKB='xkeyboard-config-2.44'


def rules(src):
    # Follow rules/meson.build with compat-rules=false (no obsolete layout aliases).
    # Keyboard compatibility/complete and its interpretations are still required.
    r=src/'rules'
    parts=re.findall(r"^    '([^']+\.part)',",(r/'meson.build').read_text().split(']',1)[0],re.M)
    if not parts or parts[-1]!='0400-layout4option_symbols.part':
        raise ValueError('XKB rule parts')
    with tempfile.TemporaryDirectory() as d:
        generated=[]
        for i,section in enumerate(['symbols','compatibility','types'],42):
            p=Path(d)/('%04d-option_%s.part'%(10*i,section))
            p.write_bytes(sp.check_output([sys.executable,r/'generate-options-symbols.py',
                '--rules-section='+section,'--xkb-config-root',src,r/'base.xml',r/'base.extras.xml']))
            generated.append(p)
        out={}
        for name in ['base','evdev']:
            files=[r/k.replace('@0@',name) for k in parts]
            data=sp.check_output([sys.executable,r/'merge.py',*files,*generated])
            for mark in [b'keycodes',b'compat',b'grp:alt_shift_toggle',b'symbols',b'types']:
                if mark not in data: raise ValueError('rules '+str(mark))
            (r/name).write_bytes(data)
            out[name]=hashlib.sha256(data).hexdigest()
    return out


def prepare(root,evidence):
    inputs.prepare(root,evidence)
    log=[]
    for name,(sub,digest) in PINS.items():
        try:
            raw=inputs.acquire(URL+sub+name+'.tar.xz',digest,log)
        finally:
            (evidence/'r10-downloads.json').write_text(json.dumps(log,indent=2)+'\n')
        with tarfile.open(fileobj=io.BytesIO(raw)) as t:
            for item in t:
                if Path(item.name).parts[:1]!=(name,): raise ValueError('wrong root')
                t.extract(item,root,filter='data')
    (evidence/'r10-rules.json').write_text(json.dumps(rules(root/XKB),indent=2)+'\n')


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
