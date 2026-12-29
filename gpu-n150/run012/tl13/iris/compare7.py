# SPDX-License-Identifier: MIT
"""Reproduce the two-build aux-map attribution on the exact CI archives."""
from pathlib import Path
import base64, hashlib, json, runpy, sys, zipfile

audit = runpy.run_path(str(Path(__file__).with_name('auxiliary.py')))['audit']


def check(ok, field):
    if not ok:
        raise ValueError(field)


def load(path, digest, role):
    check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, 'archive hash')
    with zipfile.ZipFile(path) as src:
        check(not src.testzip(), 'CRC')
        lines = src.read('iris.log').decode().splitlines()
        deps = src.read('mesa')
        sdk = ('0513c1a3b1d775676977ea3e6832231ce28f7701a0638433c1a5289bbd301d1a' if role else
               'e1370b4eadfb632cb14909fd860f072bf4d049411011b07dba69cf93b738213a')
        check(src.read('sdk').strip() == ('sha256:' + sdk).encode(), 'SDK image')
        if role:
            check(src.read('input').splitlines() == [
                b'02d403ae4f809639f72f30a8bfa6931cdd94945f',
                b'a5bc635d71fa4058ac66dca3f31612f8fd500ca7'], 'commit')
    evidence = [x for x in lines if x.startswith(
        ('TL13_RECORD ', 'TL13_BATCH ', 'TL13_STATE ', 'TL13_RO ', 'TL13_TARGET_SLOTS '))]
    report = None
    if role:
        check(lines.count('TL13_ROLES_BEGIN') == lines.count('TL13_ROLES_END') == 1, 'markers')
        record, = (x.split()[1] for x in evidence if x.startswith('TL13_RECORD '))
        report = audit(base64.b64decode(record, validate=True),
                       lines[lines.index('TL13_ROLES_BEGIN')+1:lines.index('TL13_ROLES_END')])
    return (deps, evidence), report


def verify(six, seven):
    a, _ = load(six, '7119fb588c49a128b8130c64b55d2ce5cc7d2eec1c3c09a0a06e81686ae95176', False)
    b, report = load(seven, '559a6880d90c5ec10ddcd303d86b2042c1f543d0dbe9d7cb5162cc9054b11dbc', True)
    check(a == b, 'Mesa, record or indirect data changed')
    return report


if __name__ == '__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])), sort_keys=True))
    print('Iris #6 and #7 distinct SDK digests, same Mesa and record, RO hashes, windows and target slots')
