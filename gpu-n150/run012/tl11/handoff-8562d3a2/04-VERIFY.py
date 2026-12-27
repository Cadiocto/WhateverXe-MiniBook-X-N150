"""Read-only checkpoint verification for TL11. No downloads or build triggers."""
import argparse
import hashlib
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
HEAD = 'd1238e1511c5e516381eedde1383f32ddeae0f1a'
TREE = 'e3392d17c41a0704dc40bd91e92bab5162c4832a'
DRIVER = '8562d3a223a997d377174eaa26acc34f51e47178'
V = 'gpu-n150/run012/tl11'


def require(test, error):
    if not test:
        raise SystemExit(error)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_files():
    sums = HERE / 'SHA256SUMS.txt'
    names = set()
    for line in sums.read_text(encoding='utf-8').splitlines():
        expected, rel = line.split('  ', 1)
        p = HERE / rel
        require(rel not in names and not p.is_symlink() and p.is_file()
                and p.resolve().is_relative_to(HERE), 'Invalid entry ' + rel)
        require(digest(p) == expected, 'Checksum mismatch ' + rel)
        names.add(rel)
    require('00-PROMPT-RU.txt' in names and 'recovered/TL11-lkpi-maps.patch' in names, 'Missing inputs')
    print('SHA-256 verified', len(names))


def verify_repo(repo):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])
    def rev(obj):
        return git('rev-parse', '--verify', obj).decode().strip()
    require(rev(HEAD+'^{tree}') == TREE, 'checkpoint tree')
    require(rev(HEAD+'^') == DRIVER, 'request parent')
    require(git('show', HEAD+':'+V+'/linux/request.txt').decode().strip() == DRIVER, 'request value')
    require(git('diff', '--name-only', DRIVER, HEAD).decode().splitlines() ==
            [V+'/linux/request.txt'], 'request should change only its trigger')
    git('merge-base', '--is-ancestor', HEAD, 'HEAD')
    current = rev('HEAD')
    print('Pinned driver', DRIVER)
    print('Checkout HEAD', current)
    print('Changes since snapshot base')
    print(git('log', '-10', '--oneline', HEAD+'..HEAD').decode().strip() or '(none)')
    print('Working tree')
    print(git('status', '--porcelain').decode().strip() or 'clean')
    source = HERE/'source'
    if source.is_dir():
        n = 0
        for path in source.rglob('*'):
            if not path.is_file():
                continue
            name = path.relative_to(source).as_posix()
            require(path.read_bytes() == git('show', HEAD+':'+name), 'Changed snapshot file '+name)
            n += 1
        print('Pinned Git files match', n)
    patch = HERE/'recovered/TL11-lkpi-maps.patch'
    for mode, flags in [('not applied', []), ('already applied', ['--reverse'])]:
        if subprocess.run(['git', '-C', str(repo), 'apply', '--check', *flags, str(patch)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            print('Recovered patch', mode, '(whole patch check)')
            break
    else:
        print('Recovered patch diverged or partially present. Compare each change before integration.')
    print('Use current GitHub Actions status. This program does not query or start CI.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('repo', type=pathlib.Path, nargs='?')
    args = p.parse_args()
    verify_files()
    if args.repo:
        verify_repo(args.repo.resolve(strict=True))
