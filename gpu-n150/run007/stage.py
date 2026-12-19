"""Supply exact sources to the disposable VM. No builds and no installed paths."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tarfile

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE.parent/'run006/stack-pins.json').read_text())
TREES = {
    'drmport': 'e319a7eeee41593508efcce2c238eeb6a0695e6c',
    'portmesa': '574c2e0e2ddfe6a920e0f09430502131f5d471b2',
    'portx': 'de610e314ca7fdc9b1cb9e36abd6b808fcf35e84',
    'libva': '00a6f7bdb46ebcb8fdeb4add89782bb6faea821d',
    'gmm': '5aaac07540a4fd45488f8283e6287fbc0b335013',
    'media': '6486b4db18ca8c4270c2122da70c15bf7a8d88ea',
    'ninja': 'a2903da7f05959eba7e9d809bf29befba23a6610'
}
PINS['ninja'] = dict(repo='ninja-build/ninja',sha='2daa09ba270b0a43e1929d29b073348aa985dfaa')
SUBSETS = {
    'drmport': ['usr/src/common/libdrm','usr/src/lib/libdrm','usr/src/uts/common/drm'],
    'portmesa': ['components/x11/mesa/patches'],
    'portx': ['components/x11/xorg-server/patches']
}
DIST = {
    'libdrm-2.4.134': ('https://dri.freedesktop.org/libdrm/',
        'ac5e74d157830eb8bee44c6a6bf3ad49774ef0dd2a72bdad74a8f20308b52a95'),
    'mesa-26.2.7': ('https://archive.mesa3d.org/',
        '04294f75d22e9f61cd1e050206bc48b3d39366e788f1803a3368e3d5a872ce18'),
    'xorg-server-21.1.25': ('https://www.x.org/releases/individual/xserver/',
        '6ad4e3c7b59a309b32c92e5c15ce1267110f9e13f1ac78da62361a628da1a0eb')
}


def stage(directory, evidence, download=None, *, only=None):
    directory.mkdir()
    manifest = {}
    for key, tree in TREES.items():
        if only is not None and key not in only:
            continue
        pin = PINS[key]
        rev = pin['sha']
        dest = directory/key
        url = 'https://github.com/'+pin['repo']+'.git'

        def git(*args):
            return sp.check_output(['git', '-C', str(dest), *args], text=True).strip()

        dest.mkdir()
        git('init','-q')
        git('remote','add','origin',url)
        if key in SUBSETS:
            git('config','remote.origin.promisor','true')
            git('config','remote.origin.partialclonefilter','blob:none')
            git('sparse-checkout','set',*SUBSETS[key])
        git('fetch','-q','--depth=1','--no-tags','origin',rev)
        git('checkout','-q','--detach','FETCH_HEAD')
        if git('rev-parse','HEAD') != rev or git('rev-parse','HEAD^{tree}') != tree:
            raise ValueError(key)
        if 'blob' in pin and git('rev-parse','HEAD:'+pin['path']) != pin['blob']:
            raise ValueError(pin['path'])
        if git('status','--porcelain'):
            raise ValueError('dirty '+key)
        shutil.rmtree(dest/'.git')
        manifest[key] = dict(url=url, revision=rev, tree=tree, subset=SUBSETS.get(key,[]))
        print('checked',key,rev,tree,flush=True)
    for name,(base,expected) in DIST.items():
        if only is not None and name not in only:
            continue
        dest = directory/(name+'.tar.xz')
        url = base+dest.name
        if download is not None:
            download(url,dest,expected)
        else:
            sp.run(['curl','--proto','=https','--proto-redir','=https','--retry','3',
                    '--connect-timeout','20','--max-time','240','-fsSL','-o',dest,url],check=True)
        with dest.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest() != expected:
                raise ValueError('archive hash '+name)
        with tarfile.open(dest) as t:
            for m in t:
                if Path(m.name).parts[:1] != (name,):
                    raise ValueError(m.name)
                t.extract(m,directory,filter='data')
        dest.unlink()
        manifest[name] = dict(url=url,sha256=expected)
        print('checked',name,expected,flush=True)
    evidence.write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')


if __name__ == '__main__':
    stage(Path(sys.argv[1]),Path(sys.argv[2]))
