# SPDX-License-Identifier: MIT
"""Extend the offline TL13 verifier for run 3 without changing the agent's copy."""
import json
from pathlib import Path
import runpy
import sys
import zipfile

HERE = Path(__file__).resolve().parent
RUN = 52543449441
ARTIFACT = 18155735699
REQUEST = 'd9f56efff4fcd433ea4bc443114b2b6ddb34b535'
PARENT = '51d6b7447b0c43e2df13c87efdd5e65645d2a917'
TREE = '1d3b372cda836dd2d45fb09f7c8ddc559ccc8752'
SHA = '169140e9445ad421464fbb37374eb8748c36200f0e3554599a4d0eefd8623b08'
MANIFEST = '9fb0cddf35454b04f07ebb6341ae7b7df07ae3f4bef305e41943af47366cc919'
EXPECTED = (
    b'16 synthetic cases. Private export, 1120 bytes, 3072 words, failures, duplicate and busy. '
    b'2 inconsistent cleanup replies rejected. No GPU.\n'
    b'BEGIN rejected mismatched device, unpublished ticket, single END\n'
    b'fork child denied, parent ended once\n'
)


def check_synthetic(data):
    if data != EXPECTED:
        raise ValueError('incomplete or unexpected client 3 fixture report')


def verify(directory):
    # Existing verification binds the guest, source manifest, ZIP and ELF.
    mod = runpy.run_path(str(HERE.parent / 'client/verify.py'))
    rv = mod['rv']
    meta, = rv.obj((directory / 'artifacts.json').read_bytes())['artifacts']
    rv.require(meta['workflow_run']['id'] == RUN, 'not client 3')
    pin = (ARTIFACT, REQUEST, SHA)
    rv.require(mod['INPUTS'].setdefault(RUN, pin) == pin, 'conflicting pin')
    result = mod['verify'](directory)
    rv.require(result['input_sha256'] == MANIFEST, 'unexpected source selection')
    with zipfile.ZipFile(directory / f'{ARTIFACT}.zip') as z:
        rv.require(rv.read(z, 'input') == f'{REQUEST}\n{PARENT}\n{TREE}\n'.encode(), 'source tree')
        check_synthetic(rv.read(z, 'client/synthetic.txt'))
        rv.require(len(z.infolist()) == 27, 'unexpected inventory')
    return dict(result, parent=PARENT, tree=TREE, inconsistent_cleanup_rejected=2)


if __name__ == '__main__':
    print(json.dumps(verify(Path(sys.argv[1])), indent=2, sort_keys=True))
