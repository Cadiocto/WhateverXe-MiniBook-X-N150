"""Offline-only comparison of anonymised BE records. No activation or GO."""
from pathlib import PurePosixPath
import json
import re
import sys
import uuid

ROTFB = 'db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720'
TRACK = set('firmware loader loader_config menu bootenv kernel boot_archive smf '
            'rotfb mount_policy home mate xdg dbus xauth ax101 network tray '
            'touchpad usb'.split())
PHASES = ('before', 'trial', 'returned', 'cold')

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def dataset(path):
    require(type(path) is str and path and
            all(part not in ('.','..') and re.fullmatch(r'[A-Za-z0-9._:-]+', part)
                for part in path.split('/')), 'dataset format')
    return path

def catalog(lines, active, default):
    # print_be_nodes(), parsable output, global zone, no snapshots or subdatasets.
    # No BE names, UUIDs, host or path details are returned to the caller.
    require(type(lines) is str, 'BE list')
    envs = {}
    seen = set()
    for line in lines.splitlines():
        fields = line.split(';')
        require(len(fields) == 7, 'BE columns')
        name, uid, flags, mnt, space, policy, born = fields
        require('/' not in dataset(name) and name not in envs, 'ambiguous BE')
        require(space.isascii() and space.isdecimal() and policy and
                born.isascii() and born.isdecimal(), 'BE metadata')
        if uid:
            try:
                ident = uuid.UUID(uid)
            except ValueError:
                raise ValueError('UUID format') from None
            require(ident.int and str(ident) == uid and uid not in seen, 'UUID identity')
            seen.add(uid)
        require('T' not in flags, 'temporary activation present')
        expected = ('N' if name == active else '') + ('R' if name == default else '')
        require(flags == expected, 'N/R or zone mismatch')
        require(mnt == ('/' if name == active else ''), 'unexpected BE mount')
        envs[name] = (uid, policy, born)
    for name in (active, default):
        require(name in envs and envs[name][0], 'cannot bind current or persistent BE')
    return envs

def paths(rows, root, trial):
    # Projection of ALL storage mounts. Pseudo filesystems must be reviewed separately.
    require(type(rows) is list, 'mount list')
    seen = {}
    for row in rows:
        require(type(row) is list and len(row) == 4 and
                all(type(s) is str for s in row), 'storage mount row')
        point, kind, src, mode = row
        path = PurePosixPath(point)
        require(path.is_absolute() and not point.startswith('//') and '..' not in path.parts
                and str(path) == point and point not in seen, 'ambiguous mount')
        require(kind == 'zfs' and mode in ('ro','rw'), 'unverified storage source')
        dataset(src)
        if trial:
            # Even a read-only home may expose a shared or privileged profile.
            require(src == root or src.startswith(root + '/'), 'shared trial storage')
        seen[point] = (src, mode)
    require(seen.get('/') == (root, 'rw'), 'unexpected ZFS root')
    return seen

def compare(record):
    require(type(record) is dict and set(record) == set(PHASES), 'need all four records')
    default = trial = baseline = None
    ids = set()
    for phase in PHASES:
        frame = record[phase]
        require(type(frame) is dict and set(frame) ==
                {'session','be','bootfs','mounts','hash','selection','root'}, 'record format')
        tag = frame['session']
        require(type(tag) is str and re.fullmatch('[a-f0-9]{32}', tag) and tag not in ids,
                'missing or repeated session')
        ids.add(tag)
        require(frame['selection'] == 'clear', 'unverified pending override')
        bootfs = dataset(frame['bootfs'])
        root = dataset(frame['root'])
        if phase == 'before':
            default = bootfs
        require(bootfs == default and '/' in default, 'persistent bootfs changed')
        is_trial = phase == 'trial'
        if is_trial:
            trial = root
            require(trial != default and trial.rpartition('/')[0] == default.rpartition('/')[0],
                    'not a separate BE under the same container')
        else:
            require(root == default, 'wrong return root')
        be = catalog(frame['be'], root.split('/')[-1], default.split('/')[-1])
        storage = paths(frame['mounts'], root, is_trial)
        hashes = frame['hash']
        require(type(hashes) is dict and set(hashes) == TRACK and all(
            type(d) is str and re.fullmatch('[a-f0-9]{64}', d) for d in hashes.values()),
            'missing control digest')
        require(hashes['rotfb'] == ROTFB, 'ROTFB mismatch')
        if phase == 'before':
            baseline = be, storage, hashes
        else:
            require(be == baseline[0], 'BE catalog drift')
            if not is_trial:
                require(storage == baseline[1], 'mounts changed after return')
            # trial hashes refer to independently observed protected state, not the
            # temporary profile. If inaccessible it stays unverified.
            for k in sorted(TRACK):
                require(hashes[k] == baseline[2][k], 'changed ' + k)
    return {'records': len(ids), 'differences': 0, 'hardware': 'UNVERIFIED', 'admission':'HOLD'}

def pairs(items):
    result = dict(items)
    require(len(items) == len(result), 'duplicate JSON key')
    return result

def review(stream):
    try:
        return compare(json.load(stream, object_pairs_hook=pairs))
    except (ValueError, RecursionError) as err:
        # Keep raw private inputs and JSON decoder diagnostics out of public logs.
        return {'admission':'HOLD', 'error':str(err) if type(err) is ValueError else 'invalid JSON'}

if __name__ == '__main__':
    verdict = review(sys.stdin)
    print(json.dumps(verdict))
    sys.exit(1 if 'error' in verdict else 0)
