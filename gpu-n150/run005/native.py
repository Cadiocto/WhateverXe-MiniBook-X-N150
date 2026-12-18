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


def same_output_name(build_file, destination, link):
    """Use the same STT_FILE spelling only in a disposable build directory.
    Never write the original inode or touch installed/proto files.
    """
    require(build_file.name == 'i915n' and build_file.parent.name in ('headless64','display64')
            and build_file.parent.parent.name == 'i915n', 'unexpected build path')
    saved = destination.with_name('original.saved')
    require(build_file.is_file() and not build_file.is_symlink() and
            not destination.exists() and not saved.exists(), 'invalid link workspace')
    expected = sha(build_file)
    build_file.rename(saved)
    try:
        link()
        require(build_file.is_file() and not build_file.is_symlink(), 'missing link product')
        build_file.rename(destination)
    finally:
        saved.replace(build_file)
        require(sha(build_file) == expected, 'failed to restore control')


def output_symbol(module):
    lines = sp.check_output(['/usr/bin/nm',str(module)],text=True).splitlines()
    rows = [[x.strip() for x in l.split('|')] for l in lines if l.startswith('[1]')]
    require(len(rows) == 1 and rows[0][3:5] == ['FILE','LOCL'], 'missing FILE symbol')
    return rows[0][-1]


def build(src, workspace, out):
    require(platform.system() == 'SunOS', 'guest only')
    require(src.resolve() == Path('/var/tmp/oi-gpu.native/drm').resolve()
            and out.parent.resolve() == src.parent.resolve(), 'disposable build root')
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
            original = base/'i915n'
            ld = ['/usr/bin/ld',*f['LDFLAGS'],'-o',str(original),
                  *(str(obj if x == orig else x) for x in objs)]
            (record/(kind+'.json')).write_text(json.dumps(dict(cc=cc,ld=ld),indent=2)+'\n')
            sp.run(cc,check=True)
            if kind == 'control':
                # Single-variable negative control, same exact objects and flags.
                alternate = root/'different-name'
                path_test = ld.copy()
                path_test[path_test.index('-o')+1] = str(alternate)
                sp.run(path_test,check=True)
                meta['alternate'] = sha(alternate)
                meta['names'] = [output_symbol(x) for x in (original,alternate)]
                require(meta['names'] == list(map(str,(original,alternate))) and
                        meta['alternate'] != meta['baseline'], 'STT_FILE control')
            same_output_name(original,mod,lambda: sp.run(ld,check=True))
            require(output_symbol(mod) == str(original), 'output name mismatch')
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
