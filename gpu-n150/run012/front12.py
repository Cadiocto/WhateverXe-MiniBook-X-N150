"""Opt-in differential instrumentation for the private swrast VM build.
The standalone patch contains no experiment switch and no logging."""
import hashlib,difflib,subprocess as sp,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'run011'
sys.path.insert(0,str(OLD))
import front11,nested11
from git11 import require,oid

REL='src/gallium/winsys/sw/dri/dri_sw_winsys.c'
MAP='   dri_sw_dt->map_flags = flags;'
END='''   if (dri_sw_dt->unbacked) {
      dri_sw_dt->map_flags = 0;'''
START='''   /* softpipe retains its read/write surface transfer while resolving a
    * synchronous read. The pending tiles have already been flushed to this
    * allocation. Pulling the window again would overwrite those pixels and
    * lose the outer write intent. Keep the loader transaction balanced.
    * Never borrow a dma-buf mapping or an externally supplied pointer. */
   if (dri_sw_dt->front_maps) {
      if (dri_sw_dt->front_maps == ~0u || !dri_sw_dt->mapped)
         return NULL;
      ++dri_sw_dt->front_maps;
      return dri_sw_dt->mapped;
   }
   if (dri_sw_dt->front_private && !dri_sw_dt->unbacked &&
       dri_sw_dt->fd == -1 && dri_sw_dt->data &&
       (flags & PIPE_MAP_READ_WRITE) == PIPE_MAP_READ_WRITE &&
       (flags & PIPE_MAP_UNSYNCHRONIZED))
      dri_sw_dt->front_maps = 1;
'''
FINISH='''   if (dri_sw_dt->front_maps && --dri_sw_dt->front_maps)
      return;
'''


def trace(what,flags='dri_sw_dt->map_flags'):
    return ('   if (getenv("OI12_TRACE") && dri_sw_dt->front_private)\n'
            '      fprintf(stderr, "DT12 '+what+' %p %u %u %u %d %u %u\\n", (void *)dri_sw_dt, '
            '(unsigned)('+flags+'), dri_sw_dt->map_flags, dri_sw_dt->front_maps, dri_sw_dt->fd, '
            'dri_sw_dt->width, dri_sw_dt->height);\n')


def transform(text,experiment=False):
    first=START
    last=FINISH
    if experiment:
        first=trace('map','flags')+START.replace('if (dri_sw_dt->front_private &&',
                'if (!getenv("OI12_REFERENCE") && dri_sw_dt->front_private &&')
        last=trace('unmap')+last
    changes=[('   unsigned map_flags;', '   unsigned map_flags;\n   unsigned front_maps;'),
             (MAP,first+MAP),(END,last+END)]
    if experiment:
        for mark,fn in [('get','get_image('),('put','put_image2(')]:
            p='      dri_sw_ws->lf->'+fn+'(void *)dri_sw_dt->front_private'
            changes.append((p,'   '+trace(mark).replace('\n      fprintf','\n         fprintf')+p))
        p='   return dri_sw_dt->mapped;\n}'
        changes.append((p,trace('mapped')+p))
    for a,b in changes:
        require(text.count(a)==1,'map anchor '+a)
        text=text.replace(a,b)
    return text


def apply(root,ev,edit):
    path=root/REL
    require(oid(path.read_bytes())==front11.BLOB,'winsys source')
    old=path.read_text()
    clean=transform(old)
    diff=''.join(difflib.unified_diff(old.splitlines(True),clean.splitlines(True),
                     fromfile='a/'+REL,tofile='b/'+REL))
    require(diff==(HERE/'mesa-front.diff').read_text(),'candidate drift')
    with (ev/'front-instrumented.diff').open('w') as stream:
        new=transform(old,True).replace('#include "pipe/p_state.h"','#include <stdio.h>\n#include <stdlib.h>\n#include "pipe/p_state.h"')
        edit(path,[(old,new)],stream)
    # Instrument the two transfer boundaries.
    path=root/'src/gallium/drivers/softpipe/sp_texture.c'
    require(oid(path.read_bytes())==nested11.PINS[path.name],'softpipe identity')
    with (ev/'front-instrumented.diff').open('a') as stream:
        changes=[('#include "pipe/p_defines.h"','#include <stdio.h>\n#include <stdlib.h>\n#include "pipe/p_defines.h"')]
        for tag,key in [('request','   if (!(usage & PIPE_MAP_UNSYNCHRONIZED)) {'),
                        ('resolved','      map = winsys->displaytarget_map(winsys, spr->dt, usage);')]:
            changes.append((key,'   if (spr->dt && getenv("OI12_TRACE"))\n'
                '      fprintf(stderr, "SP12 '+tag+' %p %u %d %d %d %d\\n", (void *)spr->dt, '
                '(unsigned)usage, box->x, box->y, box->width, box->height);\n'+key))
        edit(path,changes,stream)


def release(root,ev,edit):
    ctx=root/'src/gallium/frontends/dri/dri_context.c'
    glx=root/'src/glx/drisw_glx.c'
    require(oid(ctx.read_bytes())=='cfeb490ecea6c5b5e219ecd737f3c0ab800bddd5' and
            oid(glx.read_bytes())=='98c71078032de365b2d49c7d92b89e2de14300c9','Mesa loader revision')
    sp.run(['git','apply','--no-index',HERE/'mesa-release.diff'],cwd=root,check=True)
    # Diagnostic build only. Trace the boundary and the X resource ID,
    # including the valid SysV shmid 0. No extra X request or wait.
    with (ev/'release-instrumented.diff').open('w') as stream:
        mark='         cso_set_framebuffer(st->cso_context, &empty);'
        edit(ctx,[('#include "pipe/p_screen.h"','#include "pipe/p_screen.h"\n#include <stdio.h>\n#include <stdlib.h>'),
                  (mark,'         if (getenv("OI12_TRACE")) fprintf(stderr, "L12 unbind\\n");\n'+mark+
                  '\n         if (getenv("OI12_TRACE")) fprintf(stderr, "L12 returned\\n");')],stream)
        changes=[('#include <assert.h>','#include <assert.h>\n#include <stdio.h>\n#include <stdlib.h>')]
        for tag,key in [('attach','         Bool attached = XShmAttach(dpy, &pdp->shminfo);'),
                        ('detach','      XShmDetach(dpy, &pdp->shminfo);')]:
            t='if (getenv("OI12_TRACE")) fprintf(stderr, "L12 '+tag+' %d %lu\\n", pdp->shminfo.shmid, (unsigned long)pdp->shminfo.shmseg);'
            changes.append((key,key+'\n         '+t if tag=='attach' else '      '+t+'\n'+key))
        key='   driDestroyDrawable(pdp->base.dri_drawable);'
        changes.append((key,'   if (getenv("OI12_TRACE")) fprintf(stderr, "L12 destroy\\n");\n'+key))
        edit(glx,changes,stream)


def exercise(folder):
    with tempfile.TemporaryDirectory() as w:
        tmp=Path(w)
        (tmp/'soft.inc').write_bytes(nested11.functions(folder))
        parts=front11.parts((OLD/'upstream/dri_sw_winsys.c').read_bytes()).decode()
        (tmp/'front_map11.h').write_text(transform(parts,True))
        harness=(OLD/'front11.c').read_text().split('static int replay(')[0]
        harness=harness.replace('struct sw_winsys { int unused; };','''struct sw_winsys {
            void *(*displaytarget_map)(struct sw_winsys *,struct sw_displaytarget *,unsigned);
            void (*displaytarget_unmap)(struct sw_winsys *,struct sw_displaytarget *);
        };''')
        (tmp/'fixture.inc').write_text(harness)
        trial=(OLD/'nested11.c').read_text()
        # The old experiment's shim must not influence the data path.
        trial=trial.replace('reuse?borrow:','').replace('reuse?release:','')
        a=trial.index('    if(reuse){')
        trial=trial[:a]+trial[trial.index('    unsigned lost=',a):]
        trial=trial[:trial.index('static void *borrow(')]+trial[trial.index('static void trial('):]
        trial=trial.replace('trial(false);trial(true);','trial(!getenv("OI12_REFERENCE"));')
        (tmp/'trial.c').write_text(trial)
        sp.run(['gcc','-std=c11','-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer',
                '-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',
                '-I',w,tmp/'trial.c','-o',tmp/'trial'],check=True)
        for settings in ({'OI12_REFERENCE':'1'},{}):
            result=sp.check_output([tmp/'trial'],text=True,timeout=20,env=dict(settings,ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            print(result,end='')


if __name__=='__main__':exercise(Path(sys.argv[1]))
