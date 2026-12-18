"""Verify component evidence independently of the workflow conclusion."""
from pathlib import Path
import hashlib
import json
from stage import PINS, TREES, DIST, SUBSETS
from components import ORDER


def load(path):
    return json.loads(path.read_text())


def check(ok, name):
    if not ok:
        raise ValueError(name)


def verify_sources(sources):
    check(set(sources)==set(TREES)|set(DIST),'source set')
    for name, tree in TREES.items():
        pin = PINS[name]
        check(sources[name]==dict(tree=tree,revision=pin['sha'],subset=SUBSETS.get(name,[]),
              url='https://github.com/'+pin['repo']+'.git'),name)
    for name,(url,digest) in DIST.items():
        check(sources[name]==dict(url=url+name+'.tar.xz',sha256=digest),name)


def trials(ev, success):
    verify_sources(load(ev/'component-sources.json'))
    rows = load(ev/'components.json')
    focus = load(ev/'request.json')['stage'] in ('R7-F02','R7-F03')
    check(tuple(rows)==(ORDER+('va_x11',) if focus else ORDER),'trial order')
    result = {}
    for key,row in rows.items():
        raw = (ev/('build-'+key+'.log')).read_bytes()
        check(hashlib.sha256(raw).hexdigest()==row['log_sha256'],key+' digest')
        log = raw.decode(errors='replace')
        check(row['commands'] and all(' $ '+repr(cmd)+'\n' in log for cmd in row['commands']),
              key+' commands')
        ok = row['status']=='PASS'
        check(row['status'] in ('PASS','FAIL') and (row['rc']==0)==ok and
              ('error' not in row)==ok, key+' status')
        expected = {'libdrm':{'libdrm.so.2':'drmModeGetResources'},
                    'libva':{'libva.so.2':'vaInitialize','libva-drm.so.2':'vaGetDisplayDRM'}}
        if focus:
            expected.update(gmmlib={'libigdgmm.so.12':'InitializeGmm'},
                            va_x11={'libva-x11.so.2':'vaGetDisplay','libva-glx.so.2':'vaGetDisplayGLX'})
        if key in expected and ok:
            check({s:v['symbol'] for s,v in row['objects'].items()}==expected[key],key+' exports')
            for so, data in row['objects'].items():
                check(len(bytes.fromhex(data['sha256']))==32 and
                      any('SONAME' in s and s.split()[-1]==so for s in log.splitlines()),so)
                check(all(lib in log for lib in data['needed']),so+' imports')
            if key=='libva':
                check({'libva.so.2','libdrm.so.2'} <=
                      set(row['objects']['libva-drm.so.2']['needed']),'VA imports')
        result[key] = {k:v for k,v in row.items() if k!='commands'}
    if success:
        check(all(rows[n]['status']=='PASS' for n in ('libdrm','ninja','libva')),'core')
    return result


def gmm(root):
    data = load(root/'gpu-n150/evidence/run007/gmm-linux.json')
    log = (root/'local/gmm-linux.log').read_bytes()
    check(data['sha256_log']==hashlib.sha256(log).hexdigest(),'Linux reference log')
    check(len(set(data['units']))==42 and log.decode().splitlines()[-47:]==data['units']+data['elf'],
          'UMD list')
    check(log.count(b'warning:')==sum(data['warnings'].values())==177,'warnings')
    check(data['rc']==0 and 'PASS 42' in data['elf'][-1],'link')
