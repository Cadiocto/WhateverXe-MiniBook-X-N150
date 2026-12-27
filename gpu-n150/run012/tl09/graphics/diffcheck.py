"""Run the same paths in unmodified and staged clients. No X display or GPU."""
import io
import os
from pathlib import Path
import subprocess as sp
import sys

assert __debug__
root,repo,out=map(lambda x:Path(x).resolve(),sys.argv[1:4])
fixed=sys.argv[4]=='fixed'
v=repo/'gpu-n150/run012/tl06'
r=v/'display/rotate'
c=v/'composition'
up=root/'inputs/render/upstream'
fixtures=root/'inputs/render/tests'
drm=root/'work/A1/usr/src/contrib/linux/include/uapi/drm'
sys.path.insert(0,str(repo/'gpu-n150/run008'))
import fences06,va06,port
d=(drm/'drm.h').read_text()
i=(drm/'i915_drm.h').read_text()
def region(text, start, end):
    off=text.index(start)
    return text[off:text.index(end,off+len(start))]
def struct(text, name):
    return region(text,'struct '+name+' {','\n};')+'\n};\n'
def replace(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def compile_run(name,*args,cxx=False):
    cc=['g++','-std=c++17'] if cxx else ['gcc','-std=gnu11']
    exe=out/name
    sp.run([*cc,'-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer',
            '-no-pie','-fno-sanitize-recover=all','-fsanitize=undefined,address',
            '-DFIXED='+str(int(fixed)),'-I',out,'-o',exe,*args],check=True)
    # Wall-clock limit for CPU-only differential cases under parallel builds.
    sp.run([exe],check=True,timeout=180)
print('Overlay' if fixed else 'TL07 inputs', flush=True)
# Derive the exact TL06 EGLImage test. Introduce stale damage state before
# *both* draws to avoid the cancellation test inadvertently healing it.
sp.run([sys.executable,'-IB','build_test.py',out/'pixels.c'],cwd=c,check=True)
s=(out/'pixels.c').read_text()
site='assert(!n150_draw_image(&frame,&pass,source,producer,top,otop));'
assert s.count(site)==2
s=s.replace(site,'''extern void glEnable(unsigned), glScissor(int,int,int,int);
            extern void glColorMask(unsigned char,unsigned char,unsigned char,unsigned char);
            glEnable(0x0c11);
            glScissor(0,0,1,1);
            glColorMask(0,0,0,0);
            '''+site)
s=replace(s,'for (int y=0;y<H;y++)\n\t\t\t\tfor (int x=0;x<W;x++)\n\t\t\t\t\tassert(dst[(otop ? x : W-1-x)*H + H-1-y] == pixel(x,y));',
'''unsigned diff=0;
            for (int y=0;y<H;y++)
                for (int x=0;x<W;x++)
                    diff+=dst[(otop ? x : W-1-x)*H + H-1-y] != pixel(x,y);
            printf("residual scissor/color mask top=%d target=%d mismatches=%u\\n",top,otop,diff);
            assert(FIXED ? diff==0 : diff>0);
            if (!FIXED)continue;''')
(out/'pixels.c').write_text(s)
compile_run('pixels','-DN150_HOST_ADAPTER','-I',c,'-I',r,c/'frame.c',c/'x11.c',r/'rotate.c',out/'pixels.c',
            '-l:libEGL.so.1','-l:libGLESv2.so.2','-l:libgbm.so.1','-l:libxcb.so.1',
            '-l:libxcb-dri3.so.0','-l:libxcb-present.so.0')
