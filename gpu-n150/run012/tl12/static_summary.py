#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize a verified review, keeping provider gaps distinct from modules."""
from pathlib import Path
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'tl11/package'))
import review as rv
from review import require


def summary(archive, digest):
    info = rv.verify(archive, digest)
    require(not info['installable'] and info['state'] == 'HOLD', 'scope')
    data = {}
    ddl = {}
    with zipfile.ZipFile(archive) as z:
        for p in rv.PROFILES:
            prefix = 'profiles/'+p+'/'
            target = rv.obj(rv.read(z, prefix+'TARGET.json'))
            static = rv.obj(rv.read(z, prefix+'static.json'))
            require(target['isa']=='amd64' and not target['hardware_tested'] and
                    static['runtime_abi']=='UNVERIFIED', 'runtime scope')
            tree = {}
            for name in rv.LABELS:
                dep = static['dependencies'][name]
                ctf = dep['ctf_layouts']
                require(ctf['dev_info']['size'] == (1304 if p=='paired' else 720) and
                        ctf['drm_device']['size']==8528, 'expected layout')
                require(all(all(o['checks'].values()) for o in static['sets'][name].values()),
                        'module checks')
                ddl[p,name] = ctf
                tree[name] = dict(modules=target['modules'][name],
                    external_modules=dep['external_modules'], dependencies=dep['needed'],
                    symbols=dep['strong_resolution'],
                    ctf_sections={key:o['ctf_section'] for key,o in static['sets'][name].items()},
                    sdk_imports_outside_bundle={k:len(v) for k,v in
                                                dep['sdk_imports_without_packaged_provider'].items()})
            require(ddl[p,'A0']==ddl[p,'A1'], 'different CTF within '+p)
            data[p] = dict(gate=target['gate'], sdk_sha256=static['sdk_sha256'],
                           inputs=static['native_counts'], providers=target['providers'],
                           layouts=ddl[p,'A0'], trees=tree)
    require(ddl['paired','A0']['dev_info'] != ddl['stock','A0']['dev_info'], 'missing ABI split')
    return dict(review_sha256=digest, review=info, profiles=data, scope='Static only. No driver loaded.')


if __name__ == '__main__':
    print(rv.encode(summary(Path(sys.argv[1]), sys.argv[2])).decode(), end='')
