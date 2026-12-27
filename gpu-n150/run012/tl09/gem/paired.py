"""Call actual GEM methods and Gate functions across the C/Rust ABI.
Inject AS lock, devmap_unload, allocator, GEM object and counters in RAM.
First argument is a directory containing A0 and A1. Accepts cd001874 too.
"""
from pathlib import Path
import subprocess as sp,sys,hashlib
v=Path(__file__).resolve().parent
out=Path(sys.argv[2]).resolve()
gate=(out/'test-unload.i').read_text()
assert 'int main(void)' in gate
(out/'fixture.i').write_text(gate[:gate.rindex('int main(void)')])
sp.run(['gcc','-fPIC','-O1','-ffunction-sections','-fdata-sections','-fno-builtin',
        '-w','-c','fixture.i','-o','fixture.o'],cwd=out,check=True)
for a in ['A0','A1']:
    src=(Path(sys.argv[1])/a/'usr/src/uts/common/io/drm/drm-core/src/gem.rs').read_text()
    host=(v/'host.rs').read_text()
    host=host[:host.index('struct Error;')]+host[host.index('fn admit_piece'):host.index('#[cfg(work)]\nfn overlap')]
    host=host.replace('pub const ENXIO','pub const EBUSY:i32=16; pub const ENXIO')
    host=host.replace('struct Core {','''struct Core<O:GemObject> {
        marker:std::marker::PhantomData<O>,
        #[cfg(feature="npe-revoke")] live:Lock<LiveMaps<O>>,''')
    host=host.replace('impl Core {','impl<O:GemObject> Core<O> {')
    host=host.replace('Arc<Core>','Arc<Core<O>>')
    host=host.replace('admit_piece<O>', 'admit_piece<O:GemObject>')
    for t in ['Inner','GemRef','MapPriv']:
        host=host.replace('struct '+t+'<O>', 'struct '+t+'<O:GemObject>')
    host=host.replace('impl<O>','impl<O:GemObject>').replace('Result<(),i32>','Result<(),Errno>')
    host=host.replace('Err(5)','Err(Errno(5))')
    host=host.replace('struct MapPriv<O:GemObject>{','''struct MapPriv<O:GemObject>{
        #[cfg(feature="npe-revoke")] global_next:AtomicPtr<Self>,
        #[cfg(feature="npe-revoke")] space:AtomicPtr<c_void>,''')
    method=src[src.index('    pub fn revoke_mappings('):src.index('    /// Creates the GEM state of a device:')]
    private='struct LiveMaps<' in src
    host=host[:host.index('    fn stop(')]+method+'    fn stop(&self)->bool { self.revoke_mappings()'+('.unwrap_or(false)' if private else '')+' }'+host[host.index('\n}\nstruct Dev;'):]
    funcs=src[src.index('// Device-wide second index.' if private else 'struct MapGate('):src.index('/// The GEM state of one device.')]
    for name in ['record','access_cb','dup_cb','unmap_cb','unrecord','record_split','count_piece','alloc_piece','free_piece']:
        start=src.index('fn '+name+'<')
        funcs+='\n'+src[src.rindex('\n',0,start)+1:src.index('\n}',start)+2]
    host+='\nimpl std::fmt::Display for Errno { fn fmt(&self,f:&mut std::fmt::Formatter) -> std::fmt::Result { self.0.fmt(f) } }\n'
    test=host+funcs.replace('KBox::','Alloc::')+'\n'+(v/'paired.rs').read_text()
    (out/'pair.rs').write_text(test)
    for mode in (['stock','npe-revoke'] if private else ['pre-change']):
        flags=['--cfg','feature="npe-revoke"'] if mode=='npe-revoke' else []
        print(a,mode,'callbacks',hashlib.sha256(funcs.encode()).hexdigest(),flush=True)
        sp.run(['rustc','--edition=2024','--cfg',a,'--cfg','work','-Dwarnings','pair.rs','-C','link-arg=fixture.o',*flags],cwd=out,check=True)
        sp.run(['./pair'],cwd=out,check=True,timeout=10)
