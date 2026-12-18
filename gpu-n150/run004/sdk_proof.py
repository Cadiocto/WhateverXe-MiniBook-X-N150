"""Cross-check the selected clean proto, separately from the VM's running OS."""
from pathlib import Path
import json
import subprocess as sp
import sys
import chuwi_abi as m


def probe(root, out):
    facts = {}
    for rel in m.PROVIDERS:
        file = root/rel
        if not file.is_file():
            continue
        name = file.name
        obs = m.file_info(file, True)
        m.require(name not in facts and obs['elf64le_machine'] == 62)
        # Keep independent counts from elfdump/readelf. No addresses are retained.
        facts[name] = {k: obs[k] for k in ('sha256','type','sections','relocations','layout','ctf_error') if k in obs}
        facts[name]['watch'] = [r for r in obs['symbols'] if r[0] in m.WATCH]
        print(name, obs['type'], obs.get('ctf_error','parsed'), len(obs.get('layout',{})), flush=True)
        if name in ('specfs','unix'):
            with (out/(name+'-functions.txt')).open('wb') as f:
                sp.run(['ctfdump','-f',str(file)],stdout=f,check=True)
    m.require(set(facts)=={'unix','genunix','specfs','gfx_private'})
    m.require(len(facts['genunix']['layout'])==12)
    m.require(not any(r[0]=='alloc_pages' and r[-1] for r in facts['unix']['watch']))
    (out/'sdk-proof.json').write_text(json.dumps(facts,sort_keys=True,indent=2)+'\n')


if __name__ == '__main__':
    probe(*map(Path,sys.argv[1:]))
