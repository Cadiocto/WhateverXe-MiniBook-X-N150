# SPDX-License-Identifier: MIT
"""Export Merkle paths to staged i915 and LinuxKPI files."""
import base64, json, subprocess as sp, sys, tempfile, zlib
from pathlib import Path
src = Path(sys.argv[1]).resolve()
expected = dict((line.split()[0], line.split()[2]) for line in
                (Path(__file__).resolve().parents[2]/'tl11/trees.txt').read_text().splitlines())
paths = ('usr/src/contrib/linux/drivers/gpu/drm/i915',
         'usr/src/uts/common/io/linuxkpi/src', 'usr/src/uts/common/io/linuxkpi/include/linux')
with tempfile.TemporaryDirectory() as temp:
    def git(*args):
        return sp.check_output(['git', '--git-dir='+temp, '--work-tree='+str(src),
                                *args], cwd=src).decode().strip()
    git('init','-q')
    git('add','-f','.')
    root=git('write-tree')
    if root != expected[src.name]:
        raise ValueError('unexpected staged tree '+root)
    rows={}
    def collect(tree, base=''):
        for item in git('ls-tree',tree).splitlines():
            mode, kind, oid, name=item.split(maxsplit=3)
            key=base+name
            if kind=='tree' and any(d==key or d.startswith(key+'/') for d in paths):
                collect(oid,key+'/')
            else:
                rows[key]=[mode,oid]
    collect(root)
    raw=base64.b64encode(zlib.compress(json.dumps(rows,sort_keys=True).encode(),9)).decode()
    for pos in range(0,len(raw),500):
        print('TL13_TREE',src.name,pos,raw[pos:pos+500])
