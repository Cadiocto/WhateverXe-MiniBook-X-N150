"""Non-native client regressions. Use no external X display or physical renderer."""
import os,subprocess as sp,sys
from pathlib import Path
assert __debug__
os.environ.update(GALLIUM_DRIVER='llvmpipe',LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='2',EGL_PLATFORM='surfaceless',
                  MESA_SHADER_CACHE_DISABLE='true',ASAN_OPTIONS='detect_leaks=0')
for k in ('DISPLAY','WAYLAND_DISPLAY','MESA_LOADER_DRIVER_OVERRIDE'):os.environ.pop(k,None)
here=Path(__file__).resolve().parent
repo,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
out.mkdir()
def run(name,*libs):
    sp.run(['gcc','-std=c11','-O1','-Wall','-Wextra','-Werror','-fno-pie','-no-pie','-fsanitize=undefined,address',
            '-fno-sanitize-recover=all','-I',out,here/(name+'.c'),*libs,'-o',out/name],check=True)
    sp.run([out/name],check=True,timeout=30)
p=repo/'gpu-n150'
front=(p/'run011/probe11.h').read_text()
# Keep all GL scissor operations and both DrawPixels/ReadPixels pairs.
# Only the X11 half of the oracle is omitted on an EGL pbuffer.
front=front[front.index('static const unsigned int palette11'):front.index('        if (dbl) glXSwapBuffers')]
front=front.replace('printf("SCISSOR_RESULT','REQUIRE(!bad); printf("SCISSOR_RESULT')
assert 'REQUIRE(!bad)' in front
front+='''
        REQUIRE(db==GL_FRONT && rb==GL_FRONT && !dbl);
        unsigned differences=0;
        for(int y=0;y<32;y++)for(int x=0;x<32;x++)
            if (reference11(n,x,y)!=colour11(dst[31-y][x])) differences++;
        printf("GL_FRONT frame %d differences=%u/1024\\n",n,differences);
        REQUIRE(!differences);
    }
}
'''
(out/'probe.inc').write_text(front)
run('front','-l:libEGL.so.1','-l:libGL.so.1')
patch=(p/'run012/mesa-release.diff').read_text()
release=''.join(line[1:] for line in patch.splitlines(True) if line.startswith('+'))
release=release[release.index('static void\nrelease_image('):]
release=release[:release.index('\n}\n')+3]
destroy=patch[patch.index('@@ -132,11 +146,7'):].splitlines(True)
prior=''.join(line[1:] for line in destroy if line.startswith('-'))
assert prior.count('XShmDetach(')==1 and release.count('XShmDetach(')==1
(out/'close.inc').write_text('static void before(struct drisw_drawable *pdp, Display *dpy){\n'+prior+'}\n'+release)
run('close')
xi=(p/'run012/xi12.c').read_text()
locate=xi[xi.index('static int locate('):xi.index('static Firm_event event(')]
expect=xi[xi.index('static void expect('):xi.index('static void single(')]
(out/'xi.inc').write_text(locate+expect)
run('xi')
