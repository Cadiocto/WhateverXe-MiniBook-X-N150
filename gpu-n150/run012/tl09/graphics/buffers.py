"""Re-use the pinned UAPI and allocator fixtures. No display or GPU."""
import io, resource, signal, subprocess as sp, sys, tempfile
from pathlib import Path
root, repo, render = map(lambda x:Path(x).resolve(),sys.argv[1:4])
sys.path.insert(0,str(repo/'gpu-n150/run008'))
import fences06,va06,port
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
fixed = repo != (root/'repo').resolve()
print('Candidate' if fixed else 'TL07 inputs', flush=True)
src=root/'inputs/render/upstream'
def section(t,a,b):
    i=t.index(a)
    return t[i:t.index(b,i+len(a))]
def run(file,code,abort=False):
    p=tmp/file
    p.write_text(code)
    sp.run(['g++' if file.endswith('cpp') else 'gcc','-O1','-no-pie','-fno-sanitize-recover=all',
            '-fsanitize=address,undefined','-DFIXED='+str(int(fixed)),'-I',render,p,'-o',tmp/'run'],check=True)
    r=sp.run([tmp/'run'],capture_output=True,timeout=10)
    if abort:
        assert r.returncode==-signal.SIGABRT and b'syncobj->handle' in r.stderr,r
        print('Iris: original zero handle assertion reproduced',flush=True)
    else:
        assert r.returncode==0,r
        print(r.stdout.decode(),end='',flush=True)
with tempfile.TemporaryDirectory() as t:
    tmp=Path(t)
    for rel,name,apply in [(fences06.MEDIA,'mos_bufmgr.c',fences06.media),
                           (fences06.IRIS,'iris_fence.c',fences06.iris),
                           (fences06.BO,'iris_bufmgr.c',fences06.private_bo)]:
        path=tmp/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes((src/name).read_bytes())
        apply(tmp,io.StringIO(),port.edit)
    va06.apply(tmp,io.StringIO(),port.edit)
    x=(tmp/fences06.MEDIA).read_text()
    uapi=(root/'work/A1/usr/src/contrib/linux/include/uapi/drm/i915_drm.h').read_text()
    (tmp/'uapi.h').write_text(''.join(section(uapi,'struct '+s+' {','\n};')+'\n};\n' for s in (
        'drm_i915_query_item','i915_engine_class_instance','drm_i915_engine_info',
        'drm_i915_query_engine_info','drm_i915_gem_busy','drm_i915_gem_get_tiling')))
    (tmp/'source.h').write_text(section(x,'static int mos_i915_read_engines(', 'static size_t mos_bufmgr_get_engine_class_size')+
        section(x,'static int\nmos_gem_bo_busy(', 'static int\nmos_gem_bo_madvise_internal')+
        section(x,'static struct mos_linux_bo *\nmos_gem_bo_create_from_prime(', 'static int\nmos_gem_bo_flink('))
    s=(root/'inputs/va/cases.cpp').read_text().split('#include "source.h"')[0]
    s=s.replace('return mode==13 ?', 'return mode==17 ? 0 : mode==13 ?').replace('r->engines[2].engine={2,2};','r->engines[2].engine={2,0};')
    run('media.cpp',s+"""
#define DRM_CLOEXEC 1
#define DRMLISTEMPTY(h) ((h)->next==(h))
static int drmPrimeHandleToFD(int,int,int,int *fd){
    *fd=0;
    if(mode==18){errno=EIO;return -1;}
    return 0;
}
#include "source.h"
int main(){
    mos_bufmgr_gem m={}; auto b=&m.bufmgr;
    m.named.next=&m.named;
    i915_engine_class_instance ci[2]={{3,7},{4,8}};
    unsigned n=2; int rc=mos_bufmgr_query_engines(b,2,1,&n,ci);
    assert(!heap && (FIXED ? (rc==-EIO && !n && ci[0].engine_instance==7) : (!rc && n==2)));
    mos_drm_bo_alloc_prime info={7,4096,"film"};
    mode=17;
    auto p=mos_gem_bo_create_from_prime(b,&info);
    assert(FIXED ? (!p && !heap && closed==1) : !!p);
    if(p){free(p);m.named.next=&m.named;}
    mos_bo_gem w={}; w.bo.bufmgr=b; w.gem_handle=17; w.reusable=true;w.name_list.next=&w.name_list;
    int fd=-1; mode=18;
    assert(mos_gem_bo_export_to_prime(&w.bo,&fd)==-EIO && !m.lock && w.reusable);
    assert(FIXED ? (DRMLISTEMPTY(&m.named) && fd==-1) : (!DRMLISTEMPTY(&m.named) && fd==0));
    mode=0;
    assert(mos_gem_bo_export_to_prime(&w.bo,&fd)==0 && !m.lock && !w.reusable && fd==0);
    assert(m.named.next==&w.name_list && w.name_list.next==&m.named);
    puts(FIXED?"iHD duplicate, empty fd, failed export rollback and successful fd 0 PASS":"iHD duplicate, empty fd and failed export publication reproduced");
}
""")
    x=(tmp/fences06.BO).read_text()
    body=section(x,'static void\nbo_free(','static enum iris_heap')
    reap=section(x,'   list_for_each_entry_safe(struct iris_bo, bo, &bufmgr->zombie_list','   bufmgr->time = time;')
    run('bo.c',"""
#include <assert.h>
#include <stdio.h>
struct iris_bufmgr { int zombie_list; };
struct iris_bo {struct iris_bufmgr *bufmgr; int head,idle; struct {int map,userptr;} real;};
static int closed,busy=1;
#define simple_mtx_assert_locked(l)
#define iris_bo_is_real(o) 1
#define bo_unmap(o) assert(0)
#define bo_close(o) (++closed)
#define list_addtail(p,h) (*(h)=1)
#define list_del(p) (bufmgr->zombie_list=0)
#define iris_bo_busy(o) (busy)
#define list_for_each_entry_safe(t,b,h,f) for(int i=*(h);i;i--)
"""+body+'static void reap(struct iris_bufmgr *bufmgr){struct iris_bo item={.idle=1},*bo=&item;'+reap+"""
}
int main(){
    struct iris_bufmgr b={};
    struct iris_bo bo={.bufmgr=&b,.idle=1};
    bo_free(&bo);
    assert(closed==!FIXED);
    closed=0;b.zombie_list=1;
    reap(&b);assert(closed==!FIXED);
    if(FIXED){busy=0;reap(&b);assert(closed==1&&!b.zombie_list);}
    puts(FIXED?"Iris close and reap deferred until busy clears PASS":"Iris idle cache skipped busy on close and reap reproduced");
}
""")
    x=(tmp/fences06.IRIS).read_text()
    (tmp/'iris_body.h').write_text(section(x,'static uint32_t\ngem_syncobj_create','void\niris_syncobj_signal'))
    run('zero.c',(root/'inputs/render/tests/iris.c').read_text().split('int main(void)')[0]+"""
int main(void){
   struct iris_bufmgr bm={50};
   t.bad_create=1;
   assert(!iris_create_syncobj(&bm));
   clean();
   puts("Iris CREATE error: null result and wrapper released PASS");
}
""",not fixed)
