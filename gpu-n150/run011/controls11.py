"""Negative controls replayed against copies or in-memory values from a successful job."""
from copy import deepcopy
from pathlib import Path
import json,shutil,sys,tempfile
import inspect11,client11
import profiles11 as p
from git11 import read,require
import seal_session10


def refuse(controls,case,fn,*args):
    try:fn(*args)
    except (ValueError,FileNotFoundError) as e:
        controls[case]=type(e).__name__
        return
    raise AssertionError('accepted '+case)


def session(ev):
    audit=inspect11.inspect10.audit
    audit(ev)
    controls={}
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)/'evidence'
        shutil.copytree(ev,folder)
        for case in seal_session10.CASES[1:-1]:
            seal_session10.mutate(folder,None,case)
            refuse(controls,case,audit,folder)
            for original in ev.iterdir():
                if original.is_file():
                    f=folder/original.name
                    if not f.exists() or original.stat().st_mtime_ns!=f.stat().st_mtime_ns:
                        shutil.copy2(original,f)
        audit(folder)
    return controls


def native(r):
    p.validate(r)
    controls={}
    for n in ('virtual.conf','bin/client10','bin/xkbcomp.real','lib/joint9.so',
              'lib/dri/swrast_dri.so','lib/xorg/modules/input/void_drv.so',
              'lib/xorg/modules/drivers/dummy_drv.so'):
        bad=deepcopy(r)
        bad['files'][n]={}
        refuse(controls,n,p.validate,bad)
    for k in ('GALLIUM_DRIVER','LD_LIBRARY_PATH','LIBGL_ALWAYS_SOFTWARE','LD_LIBRARY_PATH_64',
              'LIBGL_DRIVERS_PATH'):
        bad=deepcopy(r)
        bad['env'][k]='softpipe' if k=='GALLIUM_DRIVER' else '/usr/lib'
        refuse(controls,k,p.validate,bad)
    for k in r['defaults']:
        bad=deepcopy(r)
        bad['defaults'][k]=str(p.relocate.MOVED/p.CONFIG[k])
        refuse(controls,k,p.validate,bad)
    for k in r['abi']:
        bad=deepcopy(r)
        bad['abi'][k]['abi']=[23,0]
        refuse(controls,k,p.validate,bad)
    for k in r['load']:
        bad=deepcopy(r)
        text=bad['load'][k]['text']
        require('CLOSE\t' in text,k)
        bad['load'][k]['text']=text.replace('CLOSE\t','MISSING\t',1)
        refuse(controls,k+'-close',p.validate,bad)
        bad=deepcopy(r)
        lines=text.splitlines()
        i=next(i for i,s in enumerate(lines) if s.startswith('SYMBOL\t'))
        lines[i]=lines[i].rsplit('\t',1)[0]+'\t/usr/lib/64/libGL.so.1'
        bad['load'][k]['text']='\n'.join(lines)
        refuse(controls,k+'-provider',p.validate,bad)
    bad=deepcopy(r)
    obj=bad['objects']['lib/libGL.so.1']
    obj['ldd']['text']+='\nlibGL.so.1 => /usr/lib/64/libGL.so.1\n'
    refuse(controls,'wrong GL path',p.validate,bad)
    return controls


def present(text):
    client11.verify(text)
    result={}
    for key,before,after in [('channel','PIXEL 0 0 0 31 ff0000 ff0000','PIXEL 0 0 0 31 ff0000 0000ff'),
                              ('y','PIXEL 0 0 0 31 ff0000','PIXEL 0 0 0 0 ff0000'),
                              ('old','PIXEL 1 0 0 31 00ff00 00ff00','PIXEL 1 0 0 31 ff0000 ff0000'),
                              ('idle','IDLE 1 ','IDLE 2 '),('complete','COMPLETE 8 ','COMPLETE 7 '),
                              ('release','RELEASE 1 ','RELEASE 2 '),
                              ('submit','SUBMIT 4 ','SUBMIT 3 '),('focus','XTEST-POINTER PASS','NO INPUT')]:
        require(before in text,key+' missing fixture')
        refuse(result,key,client11.verify,text.replace(before,after,1))
    return result


def screen(text):
    result=present(text)
    actual=client11.raster(text)
    require(actual['scissor_mismatch'][1]==0,'synchronized scissor')
    for key,before,after in [
            ('wrong-read','read=0','read=1282'),
            ('wrong-count','pixels=1024','pixels=1023'),
            ('one-different','differences=0','differences=1'),
            ('scissor','SCISSOR_RESULT 1 0','SCISSOR_RESULT 1 1')]:
        require(before in text,key+' missing fixture')
        refuse(result,key,client11.raster,text.replace(before,after,1))
    return result


def audit(ev,out):
    expected=read(ev/inspect11.FILE)
    require(expected==read(out/inspect11.FILE)==inspect11.audit(ev,out),'original')
    base=session(ev)
    with tempfile.TemporaryDirectory() as d:
        isolated=Path(d)
        for f in out.iterdir():
            if f.name!=inspect11.FILE:shutil.copy2(f,isolated/f.name)
        import contextlib,io
        with contextlib.redirect_stderr(io.StringIO()) as err:
            require(not inspect11.validated(ev,isolated),'missing review accepted')
        require('FileNotFoundError' in err.getvalue() and inspect11.FILE in err.getvalue(),'wrong failure')
        base['missing-review']='FileNotFoundError'
    return dict(stage=read(ev/'request.json')['stage'],session=base,
                native=native(read(ev/'native11.json')),
                clients={str(i):screen((ev/f'r10-{i}-client.log').read_text()) for i in (1,2)})


if __name__=='__main__':print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
