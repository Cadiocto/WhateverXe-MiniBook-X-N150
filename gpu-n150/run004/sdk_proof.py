"""Cross-check the selected clean proto, separately from the VM's running OS."""
from pathlib import Path
import json
import subprocess as sp
import re
import struct
import traceback
import zlib
import sys
import chuwi_abi as m


def ctf_reason(data):
    # Diagnostic for the clean proto only. Keep the owner's v1 reader unchanged.
    table, = struct.unpack_from('<Q',data,40)
    step,count,idx=struct.unpack_from('<HHH',data,58)
    rows=[struct.unpack_from('<IIQQQQIIQQ',data,table+i*step) for i in range(count)]
    def sec(i):
        start,length=rows[i][4:6]
        return data[start:start+length]
    i,=[j for j,r in enumerate(rows) if m.string(sec(idx),r[0])=='.SUNW_ctf']
    b=sec(i)
    magic,ver,flags=struct.unpack_from('<HBB',b)
    info=dict(magic=magic,version=ver,flags=flags,length=len(b))
    if flags==1:
        z=zlib.decompressobj()
        z.decompress(b[36:],m.LIMIT)
        info.update(end_of_stream=z.eof,tail=len(z.unused_data),tail_zero=not any(z.unused_data))
    try:
        m.layout(b,sec(rows[rows[i][6]][6]) if rows[i][6] else b'')
    except (ValueError,IndexError,struct.error,zlib.error) as e:
        info.update(error=type(e).__name__,lines=[x.lineno for x in traceback.extract_tb(e.__traceback__)
                                                if x.filename.endswith('chuwi_abi.py')])
    return info


def bindings(path,out):
    data=path.read_bytes()
    m.require(m.sha(data)=='840aa2e9f9fd3031b3b89f2a070da829cb2e455efd307de62f3ec94f1aa4fb10')
    rows=[re.search(r'fn\s+'+key+r'\s*\([^;]*?;',data.decode()) for key in ('makespecvp','specfind')]
    m.require(all(rows))
    (out/'specfs-decls.txt').write_text(''.join(x.group()+'\n' for x in rows))


def probe(root, out, rust):
    bindings(rust,out)
    facts = {}
    parent=root/m.PROVIDERS[1]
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
        if 'ctf_error' in obs:
            facts[name]['parser_diagnostic']=ctf_reason(file.read_bytes())
        if name in ('specfs','unix'):
            with (out/(name+'-functions.txt')).open('wb') as f:
                sp.run(['ctfdump','-p',str(parent),'-f',str(file)],stdout=f,check=True)
            with (out/(name+'-parent-types.txt')).open('wb') as f:
                sp.run(['ctfdump','-p',str(parent),'-t',str(file)],stdout=f,check=True)
    m.require(set(facts)=={'unix','genunix','specfs','gfx_private'})
    m.require(len(facts['genunix']['layout'])==12)
    m.require(not any(r[0]=='alloc_pages' and r[-1] for r in facts['unix']['watch']))
    (out/'sdk-proof.json').write_text(json.dumps(facts,sort_keys=True,indent=2)+'\n')


if __name__ == '__main__':
    root,out,rust=map(Path,sys.argv[1:])
    vm=out/'boot-ref'
    vm.mkdir()
    probe(Path('/'),vm,rust)
    probe(root,out,rust)
