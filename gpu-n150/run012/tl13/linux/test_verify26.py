# SPDX-License-Identifier: MIT
"""Negative checks on in-memory edits after verifying the original ZIP."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify26 as v


def audit(art, pair):
    files = v.load(26, art)
    v.verify(26, files, pair)
    total = 0

    def reject(name, old, new, check, *args):
        nonlocal total
        v.require(old in files[name] and old != new, 'invalid test edit '+name)
        sample = dict(files)
        sample[name] = sample[name].replace(old, new, 1)
        try:
            check(sample, *args)
        except ValueError:
            total += 1
        else:
            raise RuntimeError('accepted '+name+' '+repr(old))

    for label in v.rv.LABELS:
        consumed = label+'-consumed.log'
        last = files[consumed].splitlines(keepends=True)[-1]
        for old, new in ((last, b''), (last, last+last), (b'late=7', b'late=6'),
                         (b'retry=-5', b'retry=0'), (b'stops=1', b'stops=2'),
                         (b'pins=1', b'pins=0'), (b'refs=1', b'refs=0'),
                         (b'contexts=1', b'contexts=0')):
            reject(consumed, old, new, lambda rows: v.check_logs(26, rows))
        for test, token in (('halt', b'88'), ('halt', b'6 changed'), ('poststop', b'72'),
                            ('contract', b'27'), ('private', b'38'), ('words', b'6144')):
            reject(label+'-'+test+'.log', token, b'0', lambda rows: v.check_logs(26, rows))
        for profile in v.rv.PROFILES:
            group = profile+'-'+label
            obj = v.rv.checksums(files[group+'/objects.sha256'])
            for mode in v.host.matrix.inventory(pair/label):
                name = group+'/'+mode+'.map'
                for old, new in ((b'LOAD /home/', b'LOAD /wrong/'), (b'OUTPUT(', b'WRONG(')):
                    reject(name, old, new, v.check_map, group, mode, obj)
            reject(group+'.log', b'1 ELF negative', b'7 ELF negative', v.abi, group, profile)
            reject(group+'/linuxkpi.nm', b'lkpi_drm_private_done', b'lkpi_drm_private_unknown',
                   v.abi, group, profile)
            reject(group+'/linuxkpi.nm', b' T lkpi_drm_private_init', b' U lkpi_drm_private_init',
                   v.abi, group, profile)
    for name in ('inputs.sha256', 'A0.sha256', 'A1.sha256'):
        value = files[name][:64]
        reject(name, value, b'0'*64, lambda rows: v.sources(26, pair, rows))
    reject('profile.json', b'"native_executed": false', b'"native_executed": true',
           lambda rows: v.sources(26, pair, rows))
    print('Rejected', total, 'changes to manifests, profile, STOP, test counts, ABI and maps')


if __name__ == '__main__':
    audit(*(Path(x).resolve() for x in sys.argv[1:]))
