# SPDX-License-Identifier: MIT
"""Reproduce the two-stream summary in archived Present #7, in memory."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import zipfile

ARCHIVE = '1ec42282922cf72b4c950ecd059a04e351501ba16e125032e5d1c4dad35d30cb'
INPUT = b'56035fadb2679d26c91808aa8d4828fbca4756f4\n5aaf5cbdb47f37c32052acbbd5f385fef7138deb\n'


def review(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ARCHIVE:
        raise ValueError('expected artifact 18067814760 from run 52340558274')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sorted(z.namelist()) != ['avsync.log', 'compile.log', 'input', 'present.log'] or z.testzip():
            raise ValueError('incomplete ZIP')
        if z.read('input') != INPUT:
            raise ValueError('mismatched input commits')
        log = z.read('present.log').decode('ascii')
    traces = []
    for name in ('client.csv', 'composite.csv'):
        _, trace = log.split(f'BEGIN {name}\n')
        rows, log = trace.split(f'END {name}\n')
        traces.append(rows)
    join = runpy.run_path(str(Path(__file__).with_name('join.py')))['join']
    result = join(*traces)
    if result != json.loads(log):
        raise ValueError('unexpected difference with CI summary')
    return result


if __name__ == '__main__':
    print(json.dumps(review(Path(sys.argv[1])), indent=2))
