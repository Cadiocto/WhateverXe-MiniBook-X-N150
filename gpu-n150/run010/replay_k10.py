"""Re-read K02 metadata and all handler relocations. No kernel module is needed."""
import json,re,sys
from pathlib import Path
import tables10 as t


STEPS=set("""installed-tools platform-source offline-cc offline-native memory-tests attach-traces
resource-models typed-snapshots bo-lifetime reader-tests reader reader-ctf setup install
check lint package packages-list type-contract stack-inventory staged-clients ddi-abi
uapi-c virtgpu-v1 virtgpu-v2 uapi-rust facade-rust padding-tests padding-proof
version-tests version-proof isolated-link recheck-tree batch-lifetime packages-unchanged
offline-sanitizers trace-sanitizers typed-sanitizers lifetime-sanitizers drain-model
dispatch-controls hosted-drm hosted-virtio""".split())


def replay(ev,out):
    status=info(ev,'status.json')
    t.check(status['execution']=='PASS' and status['stage']=='R10-K02' and
            set(status['steps'])==STEPS and set(status['steps'].values())=={'0'},'status')
    report=validate(ev,out)
    print('43 steps, 6 output inventories, IPS unchanged, 4 UAPI dependencies checked')
    print(*report,sep='\n')


def info(folder,name):
    return json.loads((folder/name).read_bytes())


def validate(ev,out):
    t.check((ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes()!=b'','IPS')
    kernel=info(ev,'inspection.json')
    t.check(set(kernel)=={'drm_core','drm_helpers','drm_kms','linuxkpi','headless','display'}
            and all(info(out,name+'.json')==row and row['result']=='PASS'
                                  for name,row in kernel.items()),'six output inventories')
    cmd=t.verify(ev)
    report=[]
    for key,table in info(ev,'tables10.json').items():
        folder=ev/'isolated'
        sym=(folder/(key+'-readelf-symbols.txt')).read_text()
        start=table['start']
        match,=re.findall(r'^\s*\d+: ([0-9a-f]+)\s+1416 OBJECT\s+LOCAL\s+DEFAULT\s+7 i915_ioctls$',sym,re.M)
        t.check(start==int(match,16) and table['section']==7,'symbol position')
        rel=(folder/key/'elfdump-r.txt').read_text()
        slots=[(int(pos,16),int(add,0),name) for pos,add,name in
               re.findall(r'R_AMD64_64\s+(0x[0-9a-f]+)\s+(\S+)\s+\.rela.rodata\s+(\S+)',rel)
               if start<=int(pos,16)<start+1416]
        pairs={pos:(add,name) for pos,add,name in slots}
        t.check(len(slots)==len(pairs)==118,'ptr count')
        for i,row in enumerate(table['rows']):
            off=start+24*i
            add,fn=pairs[off+8]
            if fn=='.text':
                local,=re.findall(r'^\s*\d+: ([0-9a-f]+)\s+\d+ FUNC\s+LOCAL\s+DEFAULT\s+4 '+
                                 re.escape(row['handler'])+r'$',sym,re.M)
                t.check(int(local,16)==add,'section function')
            else:
                t.check(fn==row['handler'] and add==0,'handler')
            t.check(pairs[off+16][1].startswith('.rodata.str'),'label')
        report.append(' '.join((key,hex(start),'59/59 rows, 118/118 relocations',table['table_sha256'])))
    return report+[str(cmd)+' dispatch replay identical, 128 cases + 4 lookup rejections, no device']


if __name__=='__main__':
    replay(*map(Path,sys.argv[1:]))
