"""Generate the provider and mapfile comparison from an unpacked evidence archive."""
from pathlib import Path
import json
import re
import sys


def report(d):
    inventory=json.loads((d/'inspection.json').read_text())
    text=(d/'effective-ddi.mapfile').read_text()
    names=list(re.findall(r'^\s*(\w+)\s*\{\s*FLAGS\s*=\s*EXTERN\s*;?\s*\}',text,re.M))
    ddi=set(names)
    if len(names)!=len(re.findall(r'^\s*\w+\s*\{[^\n]*EXTERN',text,re.M)):
        raise RuntimeError('Unclassified mapfile lines')
    records={}
    for name,data in inventory.items():
        refs=set((d/(name+'-imports.txt')).read_text().splitlines())
        deps=[n.rsplit('/',1)[1] for n in data['deps']]
        providers={}
        for module in deps+['unix','genunix']:
            providers[module]=set((d/(module+'-exports.txt')).read_text().splitlines())
        rows=dict(line.split('\t') for line in (d/name/'resolution.tsv').read_text().splitlines())
        if set(rows)!=refs or data['imports']!=len(refs):
            raise ValueError(name+' truncated reference list')
        chosen={}
        multiple={}
        for ref in sorted(refs):
            matches=[m for m in providers if ref in providers[m]]
            if not matches or set(matches)!=set(rows[ref].split(',')):
                raise ValueError(name+' '+ref+': missing provider or inconsistent resolution')
            if len(matches)>1:
                multiple[ref]=matches
            # kobj_lookup_all searches the explicit module list first.
            # Do not resolve two explicit providers by lexical order.
            explicit=set(matches)&set(deps)
            if len(explicit)>1 or (not explicit and len(matches)>1):
                raise ValueError('ambiguous provider '+ref)
            chosen[ref]=matches[0]
        kernel={ref for ref,p in chosen.items() if p in ('unix','genunix')}
        records[name]={'count':len(refs),'by_provider':{k:list(chosen.values()).count(k) for k in providers},
                       'multiple_candidates':multiple,'kernel_in_ddi':sorted(kernel&ddi),
                       'kernel_outside_ddi':sorted(kernel-ddi),'symbols':chosen}
    return {'ddi_entries':len(names),'ddi_names':len(ddi),'modules':records}


if __name__=='__main__':
    print(json.dumps(report(Path(sys.argv[1])),indent=2))
