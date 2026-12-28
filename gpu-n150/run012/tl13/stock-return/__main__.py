# SPDX-License-Identifier: MIT
"""Read-only preflight. Compare stock observations, never activate a BE."""
import hashlib
import re
import sys
import zipfile

FILES = {'__main__.py', 'stock.py', 'check1a.py', 'probe.py', '00-START-RU.md'}


def verify(path):
    with zipfile.ZipFile(path, 'r') as z:
        if (len(z.infolist()) != len(FILES)+1 or
                set(z.namelist()) != FILES | {'SHA256SUMS.txt'} or
                any(f.file_size > 32768 or f.is_dir() for f in z.infolist())):
            raise ValueError()
        expected = ''.join(hashlib.sha256(z.read(name)).hexdigest()+'  '+name+'\n'
                           for name in sorted(FILES)).encode('ascii')
        if z.read('SHA256SUMS.txt') != expected:
            raise ValueError()


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        print('Use python3 -IB. HOLD.')
        return 2
    try:
        verify(sys.argv[0])
    except Exception:
        print('ZIP integrity error. HOLD.')
        return 2
    if sys.argv[1:] == ['--verify']:
        print('ZIP OK. No system checks. HOLD.')
        return 0
    if sys.argv[1:] not in ([], ['--compare']):
        print('Usage: python3 -IB OI-N150-STOCK-RETURN-RU.zip [--verify | --compare]')
        return 2
    try:
        import stock
        return stock.main(len(sys.argv) == 2)
    except (Exception, KeyboardInterrupt):
        print('Incomplete observation. HOLD.')
        return 3


if __name__ == '__main__':
    sys.exit(main())
