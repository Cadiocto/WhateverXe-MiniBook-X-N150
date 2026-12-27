"""Execute unchanged Rust callback bodies against host reference and HAT fixtures."""
from pathlib import Path
import sys, subprocess as sp, tempfile, hashlib
root = Path(sys.argv[1]).resolve()
v = Path(__file__).resolve().parent
for arch in ('A0','A1'):
    for tree in ('dev','work'):
        src = (root/tree/arch/'usr/src/uts/common/io/drm/drm-core/src/gem.rs').read_text()
        items = []
        if tree == 'work':
            items.append(src[src.index('struct MapGate('):src.index('/// The GEM state of one device.')])
        for name in ('access_cb','dup_cb','unmap_cb','unrecord','record_split','count_piece','alloc_piece','free_piece'):
            start=src.index('fn '+name+'<')
            items.append(src[src.rindex('\n',0,start)+1:src.index('\n}',start)+2])
        bodies='\n'.join(items)
        print(arch,tree,hashlib.sha256(bodies.encode()).hexdigest(),flush=True)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'check.rs'
            p.write_text((v/'host.rs').read_text()+bodies.replace('KBox::new(', 'Alloc::new('))
            sp.run(['rustc','--edition=2024','--cfg',arch,'--cfg',tree,'-Dwarnings',p,'-o',p.with_suffix('')],check=True)
            sp.run([p.with_suffix('')],check=True)
