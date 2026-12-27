"""Test the pinned OpenIndiana build action without a device or a network."""
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'ci'))
import prepare


def check(pinned):
    """Run only the generated dependency-check block against in-memory fixtures."""
    with tempfile.TemporaryDirectory() as work:
        action = Path(work) / '.gpu-vm'
        (action / 'conf').mkdir(parents=True)
        for part in ('index.js', 'conf/202610-build.conf'):
            shutil.copyfile(pinned / part, action / part)
        prepare.configure_launcher(action, tl11_kvm=True)
        src = (action / 'index.js').read_text()
        start = src.index("if (fs.existsSync('/dev/kvm'))")
        block = src[start:src.index('\n    }', start)+6]
        js = r"""
const path = require('node:path');
const assert = require('node:assert/strict');
const __dirname = path.join(process.cwd(),'.gpu-vm');
const scene=process.argv[1];
let events=[], available=(scene==='available');
const fs={existsSync:()=>scene!=='missing',constants:{R_OK:4,W_OK:2},accessSync:(dev,flags)=>{
    assert.equal(dev,'/dev/kvm'); assert.equal(flags,6);
    events.push('fs'); if(!available)throw new Error('device unavailable');
}};
const exec={exec:async (cmd,args)=>{
    assert.equal(cmd,'/usr/bin/python3');
    assert.deepEqual(args,['-IB',path.join(process.cwd(),'gpu-n150','ci','kvm_preflight.py'),'check-device']);
    events.push('api'); if(scene==='refuse')throw new Error('device denied');
    available=(scene!=='readonly');
}};
(async()=>{let error=null;
try{ """ + block + r""" }catch(e){error=e.message;}
assert.deepEqual(events,scene==='missing'?[]:(scene==='refuse'?['api']:['api','fs']));
assert.equal(error,scene==='refuse'?'device denied':(scene==='readonly'?'device unavailable':null));
})().catch(err=>{console.error(err); process.exitCode=1;});
"""
        for scene in ('available', 'reset', 'refuse', 'missing', 'readonly'):
            sp.run(['node', '-e', js, scene], cwd=work, check=True, timeout=15)
            print('TL11 launcher fixture', scene, 'OK')


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve(strict=True))
