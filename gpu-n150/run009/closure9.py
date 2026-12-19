"""Cross-consumer audit of the actual amd64 ldd transcripts. No ELF is executed."""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import contract as c
from contract import require
import ledger9
from relocate import MOVED, PRIVATE, runpath

SYSTEM = {'/lib/64', '/usr/lib/64', '/usr/gcc/14/lib/amd64', '/usr/clang/21/lib'}


def provider_map(text):
    found = {}
    for line in text.splitlines():
        fields = line.split()
        require(len(fields) == 3 and fields[1] == '=>', 'incomplete ldd record')
        name, _, raw = fields
        require(name not in found and raw.startswith('/') and Path(raw).name == name,
                'duplicate or misnamed provider '+name)
        resolved = os.path.normpath(raw)
        if name in PRIVATE:
            require(resolved == str(MOVED/PRIVATE[name]), 'non-private provider '+name)
        else:
            require(str(Path(resolved).parent) in SYSTEM, 'unexpected system path '+raw)
        found[name] = resolved
    require(found, 'no loader records')
    return found


def closure(files, records):
    require(set(files) == set(records), 'different consumers')
    providers = {}
    direct = defaultdict(list)
    users = defaultdict(list)
    for consumer, row in files.items():
        tags = row['tags']
        require(tags['RPATH'] == tags['RUNPATH'] == [runpath(consumer)], 'path tags '+consumer)
        require(records[consumer]['rc'] == row['ldd_rc'] == 0, 'ldd status')
        observed = provider_map(records[consumer]['text'])
        require(row['paths'] == observed, 'ledger mismatch '+consumer)
        need = tags['NEEDED']
        require(need and len(need) == len(set(need)) and set(need) <= set(observed), 'direct deps')
        for name, path in observed.items():
            require(providers.setdefault(name, path) == path, 'mixed providers '+name)
            users[name].append(consumer)
            if name in need:
                direct[name].append(consumer)
            if name in PRIVATE:
                child = PRIVATE[name]
                require(child in files and files[child]['tags'].get('SONAME') == [name],
                        'missing or wrong SONAME '+name)
                for dep, target in files[child]['paths'].items():
                    require(observed.get(dep) == target, 'lost dependency of '+name+' for '+consumer)
    items = {n: dict(path=p, private=n in PRIVATE, direct=sorted(direct[n]),
                     consumers=sorted(users[n])) for n, p in providers.items()}
    return dict(consumers=len(files), rows=sum(map(len, users.values())),
                direct=sum(map(len, direct.values())), names=len(providers),
                private_names=len(set(providers) & set(PRIVATE)),
                private_rows=sum(len(v) for n,v in users.items() if n in PRIVATE),
                private_direct=sum(len(v) for n,v in direct.items() if n in PRIVATE),
                providers=items)


def audit(ev):
    inventory = ledger9.ledger(ev)
    require(inventory['execution'] == 'PASS' and set(inventory['moved']) == set(c.RUNTIME),
            'requires complete VM evidence')
    runtime = json.loads((ev/'r9-runtime.json').read_bytes())
    proof = closure(inventory['moved'], {k:v['ldd'] for k,v in runtime['files'].items()})
    require(set(c.LIBS) <= set(proof['providers']), 'joint stack')
    proof['stage'] = inventory['stage']
    return proof


if __name__ == '__main__':
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
