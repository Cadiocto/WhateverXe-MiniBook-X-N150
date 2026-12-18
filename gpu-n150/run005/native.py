"""Recompile one private TU and relink against the same objects, outside proto."""
import hashlib
import json
from pathlib import Path
import platform
import shlex
import subprocess as sp
import sys
from isolate import prepare, require, UNIT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flags(path, variant):
    f = {k:shlex.split(v) for k,v in (line.split(' = ',1)
         for line in path.read_text().splitlines() if ' = ' in line)}
    require(('-DI915N_DISPLAY' in f['CPPFLAGS']) == (variant == 'display'), 'variant')
    require('-ztype=kmod' in f['LDFLAGS'] and 'defs' in f['LDFLAGS'], 'link')
    require(f['BASENAME_CPPFLAG'] == ['-DKBUILD_BASENAME='], 'basename')
    return f


def build(src, workspace, out):
    require(platform.system() == 'SunOS', 'guest only')
    out.mkdir()
    copy = out/'copy'
    prepare(src, copy)
    dest = workspace/'static-inputs'/'isolated'
    dest.mkdir()
    evidence = workspace/'evidence'/'isolated'
    evidence.mkdir()
    summary = {}
    for variant, expected in [('headless',158), ('display',292)]:
        base = src/'usr/src/uts/intel/i915n'/(variant+'64')
        f = flags(base/'i915n.flags.mk', variant)
        folder = out/variant
        folder.mkdir()
        record = evidence/variant
        record.mkdir()
        objs = sorted((base/'obj').rglob('*.o'), key=str)
        orig = base/'obj/illumos/i915_illumos.o'
        require(len(objs) == expected and orig in objs, 'TU list')
        paths = {str(x.relative_to(base)):sha(x) for x in objs}
        meta = dict(objects=expected, baseline=sha(base/'i915n'), original_tu=sha(orig))
        for kind, source in [('control',src/UNIT), ('candidate',copy/UNIT.name)]:
            root = folder/kind
            root.mkdir()
            obj = root/'i915_illumos.o'
            mod = root/'i915n'
            cc = ['/usr/gcc/14/bin/gcc',*f['CFLAGS'],*f['CPPFLAGS'],
                  '-DKBUILD_BASENAME="i915_illumos"',*f['DEPFLAGS'],str(obj.with_suffix('.d')),
                  '-c',str(source),'-o',str(obj)]
            ld = ['/usr/bin/ld',*f['LDFLAGS'],'-o',str(mod),
                  *(str(obj if x == orig else x) for x in objs)]
            (record/(kind+'.json')).write_text(json.dumps(dict(cc=cc,ld=ld),indent=2)+'\n')
            sp.run(cc,check=True)
            sp.run(ld,check=True)
            meta[kind+'_tu'] = sha(obj)
            meta[kind] = sha(mod)
            if kind == 'control':
                require(sha(obj) == sha(orig), 'control object drift')
                require(sha(mod) == meta['baseline'], 'control link drift')
                continue
            require(sha(mod) != meta['baseline'], 'candidate missing')
            for label, cmd in [('nm',['/usr/bin/nm'])]+[
                    ('elfdump-'+x, ['/usr/bin/elfdump','-'+x]) for x in 'edcsr']:
                with (record/(label+'.txt')).open('wb') as stream:
                    sp.run([*cmd,str(mod)],stdout=stream,check=True)
            require('|n150_test_attach' in (record/'nm.txt').read_text(), 'candidate symbol')
            (dest/variant).write_bytes(mod.read_bytes())
        require(paths == {str(x.relative_to(base)):sha(x) for x in objs}
                and meta['baseline'] == sha(base/'i915n'), 'upstream output drift')
        summary[variant] = meta
        print(variant,meta,flush=True)
    (evidence/'links.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__ == '__main__':
    build(*map(Path,sys.argv[1:]))
