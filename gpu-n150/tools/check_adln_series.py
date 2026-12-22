#!/usr/bin/env python3
"""Check the inactive patch stack on a fresh, complete, local pinned Git tree."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PIN = 'f65a9df3079f57a8479cd1d966bcd400e5def710'
BASE = '5b76c9ffaa7515e765dc6e778c56b5c35d144f21'
PORT = Path('usr/src/uts/intel/io/i915n/illumos')
# The independent byte reference for the Rust layer is its post-apply tree.
RUST = '0a64577e4177858d390e2d61b11ef7bd40f58322'


def git(repo, *args):
    return subprocess.check_output(['git', '-c', 'core.autocrlf=false',
                                    '-C', str(repo), *args]).decode().strip('\n')


def require(ok, label):
    if not ok:
        raise SystemExit('FAIL ' + label)


def inventory(root, tree):
    files = git(root, 'ls-tree', '-rz', tree).rstrip('\0').split('\0')
    require(len(files) == 1579, 'incomplete checkout')
    for record in files:
        meta, name = record.split('\t', 1)
        mode, kind, expected = meta.split()
        path = root / name
        require(kind == 'blob' and path.is_file() and not path.is_symlink(), name)
        require(mode == ('100755' if path.stat().st_mode & 0o111 else '100644'), name)
        data = path.read_bytes()
        require(hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() == expected, name)
    require(not git(root, 'status', '--porcelain', '-uall'), 'unclean checkout')
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pinned_repository', type=Path)
    parser.add_argument('--host', action='store_true',
                        help='also run Linux host ELF checks on the applied tree')
    parser.add_argument('--plan-dir', type=Path, help='new inventory directory with --host')
    parser.add_argument('--review', action='store_true',
                        help='source apply and reverse for separate, unbuilt Rust drafts')
    opt = parser.parse_args()
    require(not opt.plan_dir or opt.host, '--plan-dir requires --host')
    src = opt.pinned_repository.resolve(strict=True)
    require(git(src, 'rev-parse', PIN + '^{tree}') == BASE, 'source pin')
    patches = sorted((ROOT / 'patches').glob('[0-9][0-9][0-9][0-9]-*.patch'))
    require(len(patches) >= 7 and [int(p.name[:4]) for p in patches] ==
            list(range(1, len(patches) + 1)), 'patch inventory')
    with TemporaryDirectory(prefix='adln-check-') as tmp:
        dst = Path(tmp)
        git(dst, 'init', '-q')
        git(dst, 'fetch', '-q', '--no-tags', '--depth=1', str(src), PIN)
        git(dst, 'checkout', '--quiet', '--detach', PIN)
        print('PIN', PIN, 'tree', BASE, 'blobs', inventory(dst, BASE))
        trees = [BASE]
        for patch in patches:
            stat = git(dst, 'apply', '--stat', str(patch))
            git(dst, 'apply', '--index', '--check', str(patch))
            git(dst, 'apply', '--index', str(patch))
            trees.append(git(dst, 'write-tree'))
            require(trees[-1] != trees[-2], 'empty patch')
            print('APPLY', patch.name, hashlib.sha256(patch.read_bytes()).hexdigest())
            print('TREE', trees[-1], stat.splitlines()[-1].strip())
        require(trees[1] == RUST, 'unreviewed Rust tree')
        require(trees[7] == '616990e90b3dba97f582dc8a593c1400e183b276',
                'unreviewed 0007 tree')
        files = sorted((ROOT / 'memory').glob('adln_*.[ch]'))
        require(len(files) >= 14 and {p.name for p in files} ==
                {p.name for p in (dst / PORT).glob('adln_*.[ch]')}, 'C/H inventory')
        require(set(git(dst, 'diff', '--name-only', RUST, trees[-1]).splitlines()) ==
                {str(PORT / p.name) for p in files}, 'unexpected patch path')
        for f in files:
            require(f.read_bytes() == (dst / PORT / f.name).read_bytes(), f.name)
        print('BYTE-IDENTICAL', len(files), 'C and header files')
        if opt.host:
            cmd = [sys.executable, '-I', '-B', str(ROOT / 'tools/adln_isolated.py'),
                   str(dst), '--memory', str(dst / PORT)]
            if opt.plan_dir:
                cmd.extend(['--plan-dir', str(opt.plan_dir)])
            sys.stdout.flush()
            subprocess.run(cmd, check=True)
        if opt.review:
            require(len(patches) == 7, 'review needs exactly 0001..0007')
            print('REVIEW ONLY: no Rust compilation, FFI invocation or module build')
            review = [
                ('0008-gem-commit-after-insert.patch', 'eaedb28eeb672b9d1475b0f31849bf2d00014c15'),
                ('0009-gem-two-core-check.patch', 'd261675bac1e0624ddf4da5aa4ffb68553f43c81'),
            ]
            for leaf, expected in review:
                patch = ROOT / 'patches/review' / leaf
                stat = git(dst, 'apply', '--stat', str(patch))
                git(dst, 'apply', '--index', '--check', str(patch))
                git(dst, 'apply', '--index', str(patch))
                trees.append(git(dst, 'write-tree'))
                require(trees[-1] == expected, leaf)
                patches.append(patch)
                print('DRAFT', leaf, hashlib.sha256(patch.read_bytes()).hexdigest())
                print('TREE', trees[-1], stat.splitlines()[-1].strip())
        for patch, previous in reversed(list(zip(patches, trees[:-1]))):
            git(dst, 'apply', '--index', '--reverse', '--check', str(patch))
            git(dst, 'apply', '--index', '--reverse', str(patch))
            require(git(dst, 'write-tree') == previous, patch.name + ' reverse tree')
            print('REVERSE', patch.name[:4], previous)
        print('PASS restored blobs', inventory(dst, BASE), 'source only')


if __name__ == '__main__':
    main()
