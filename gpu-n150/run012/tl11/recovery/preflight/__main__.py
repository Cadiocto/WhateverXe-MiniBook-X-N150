"""Execute a self-contained baseline check from the downloaded archive."""
import hashlib
import re
import sys
import zipfile


def verify(path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if len(names) != len(z.infolist()) or 'SHA256SUMS.txt' not in names:
            raise ValueError('bad index')
        seen = {'SHA256SUMS.txt'}
        for row in z.read('SHA256SUMS.txt').decode('ascii').splitlines():
            sha, name = row.split('  ', 1)
            if (not re.fullmatch('[a-zA-Z0-9._/-]+', name) or name in seen
                    or hashlib.sha256(z.read(name)).hexdigest() != sha):
                raise ValueError('bad entry')
            seen.add(name)
        if names != seen or not {'__main__.py','probe.py','check1a.py'} <= names:
            raise ValueError('incomplete')
        return len(seen)-1


def main():
    try:
        n = verify(sys.argv[0])
    except Exception:
        print('ZIP: checksum or format error. STOP.')
        return 2
    if sys.argv[1:] == ['--verify']:
        print('ZIP OK (%d files checked). No hardware test.' % n)
        return 0
    prior = None
    if (len(sys.argv) == 3 and sys.argv[1] == '--compare' and
            re.fullmatch('[a-f0-9]{24}', sys.argv[2])):
        prior = sys.argv[2]
    elif len(sys.argv) != 1:
        print('Usage: python3 -I -B OI-N150-FIRST-PREFLIGHT-RU.zip [--verify | --compare HEX24]')
        return 2
    import probe
    return probe.main(prior)


if __name__ == '__main__':
    sys.exit(main())
