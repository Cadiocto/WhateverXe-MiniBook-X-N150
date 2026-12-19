"""Diagnostic control. Force software surfaceless EGL."""
import ctypes as c,os
import sys
if not sys.platform.startswith("linux") or sys.argv[1:]!=["--surfaceless-software"] or not __debug__:raise SystemExit(2)
os.environ.update(EGL_PLATFORM='surfaceless',LIBGL_ALWAYS_SOFTWARE='true',GALLIUM_DRIVER='softpipe')
E=c.CDLL('libEGL.so.1')
P=c.c_void_p
I=c.c_int
U=c.c_uint
F=c.c_float
A=c.POINTER(I)
def f(lib,n,restype,*args):
 fn=getattr(lib,n);fn.restype=restype;fn.argtypes=args;return fn
def ints(*args):return (I*len(args))(*args)
disp=f(E,'eglGetDisplay',P,P)(None)
assert f(E,'eglInitialize',I,P,A,A)(disp,None,None)
assert f(E,'eglBindAPI',I,U)(0x30a2)
cfg=P()
n=I()
assert f(E,'eglChooseConfig',I,P,A,c.POINTER(P),I,A)(disp,ints(0x3033,1,0x3040,8,0x3024,8,0x3023,8,0x3022,8,0x3038),c.byref(cfg),1,c.byref(n)) and n.value
ctx=f(E,'eglCreateContext',P,P,P,P,A)(disp,cfg,None,ints(0x3038))
surf=f(E,'eglCreatePbufferSurface',P,P,P,A)(disp,cfg,ints(0x3057,32,0x3056,32,0x3038))
assert f(E,'eglMakeCurrent',I,P,P,P,P)(disp,surf,surf,ctx)
G=c.CDLL('libGL.so.1')
s=f(G,'glGetString',c.c_char_p,U)
print(s(0x1f01),s(0x1f02))
assert b'softpipe' in s(0x1f01)
err=f(G,'glGetError',U)
cc=f(G,'glClearColor',None,F,F,F,F)
sc=f(G,'glScissor',None,I,I,I,I)
read=f(G,'glReadPixels',None,I,I,I,I,U,U,P)
data=(c.c_ubyte*4)()
def rd(x,y):
 read(x,y,1,1,0x1908,0x1401,data)
 return list(data[:3]),err()
for i,what in enumerate([False,True]):
 cc(1,0,1,1);G.glClear(0x4000);G.glFinish();print('magenta',rd(2,2))
 for n in range(2):
  G.glEnable(0xc11)
  for j,(x,y) in enumerate([(0,31),(31,31),(0,0),(31,0),(16,15)]):
   color=[0xff0000,0x00ff00,0x0000ff,0xffff00,0x00ffff][(j+n)%5]
   exp=[(color>>k)&255 for k in (16,8,0)]
   sc(x,y,1,1);cc(*(a/255 for a in exp),1);G.glClear(0x4000)
   if what:G.glFinish()
   print(what,n,x,y,exp,rd(x,y))
  G.glDisable(0xc11)
  G.glFinish()
V=f(G,'glViewport',None,I,I,I,I)
pos=f(G,'glRasterPos2f',None,F,F)
draw=f(G,'glDrawPixels',None,I,I,U,U,P)
G.glDrawBuffer(0x0404);G.glReadBuffer(0x0404)
G.glDisable(0xbd0)
V(0,0,32,32)
G.glPixelStorei(0xd05,1);G.glPixelStorei(0xcf5,1)
assert err()==0
for n in (0,1):
 a=(c.c_ubyte*4096)()
 b=(c.c_ubyte*4096)()
 for y in range(32):
  for x in range(32):
   i=(x>=16)+(y<16)*2
   if x in range(14,18) and y in range(14,18):i=4
   color=[0xff0000,0x00ff00,0x0000ff,0xffff00,0x00ffff][(i+n)%5]
   off=(y*32+x)*4
   a[off:off+4]=[(color>>k)&255 for k in (16,8,0)]+[255]
 cc(0,0,0,1);G.glClear(0x4000);pos(-1,-1);draw(32,32,0x1908,0x1401,a);G.glFinish();assert not err()
 read(0,0,32,32,0x1908,0x1401,b)
 print('frame',n,'error',err(),'mismatch',sum(x!=y for x,y in zip(a,b)))
 assert bytes(a)==bytes(b)
