"""Supplemental F-only dependencies. Source hashes from the pinned OI recipes."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tarfile
import stage

EXTRA = {
    'mako-1.4.3':'cd6537fe88d5fec315c55c2f8529bc4ce7a9a352ad7db3eeaa6a66e2dd4ec37a',
    'markupsafe-3.0.4':'2e9ad7dd851bf45fab9f75cbff4cb493fee9979e8d8c7c9c3ee119022518edd6',
    'pyyaml-6.0.3':'d76623373421df22fb4cf8817020cbb7ef15c725b9d5e45f17e189bfc384190f',
    'packaging-26.3':'94edc256424af38762eb31306eed28beb9f0efc50a8837492c9d6fd6004aed79',
    'util-macros-1.20.2':'9ac269eba24f672d7d7b3574e4be5f333d13f04a7712303b1821b2a51ac82e8e'
}


def fetch(url):
    return sp.check_output(['curl','--proto','=https','--proto-redir','=https',
                            '--retry','3','--connect-timeout','20','--max-time','90',
                            '-fsSL',url])


def prepare(base, evidence, download=None, *, only=None):
    base.parent.mkdir(parents=True,exist_ok=True)
    stage.stage(base,evidence/'component-sources.json',download,only=only)
    extras = {}
    for key,digest in EXTRA.items():
        if only is not None and key not in only:continue
        name,version = key.rsplit('-',1)
        if name=='util-macros':
            url = 'https://www.x.org/releases/individual/util/'+key+'.tar.xz'
        else:
            req = json.loads(fetch(f'https://pypi.org/pypi/{name}/{version}/json'))
            url, = [f['url'] for f in req['urls'] if f['packagetype']=='sdist'
                    and f['digests']['sha256']==digest]
            if not url.startswith('https://files.pythonhosted.org/'):
                raise ValueError(url)
        raw = fetch(url)
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError(key)
        archive = base/(key+'.dist')
        archive.write_bytes(raw)
        with tarfile.open(archive) as t:
            for m in t:
                if Path(m.name).parts[:1]!=(key,):
                    raise ValueError(m.name)
                t.extract(m,base,filter='data')
        archive.unlink()
        extras[key] = dict(url=url,sha256=digest)
        print('checked userland dependency',key,digest,flush=True)
    (evidence/'userland-deps.json').write_text(json.dumps(extras,indent=2)+'\n')


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
