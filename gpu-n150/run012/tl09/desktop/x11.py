"""Optional host-header test. Build but never run the X11/GLX clients."""
import os
from pathlib import Path
import subprocess as sp
import sys
import runpy

assert __debug__
repo,out,include=(Path(v).resolve() for v in sys.argv[1:])
here=Path(__file__).resolve().parent
os.environ.pop('DISPLAY',None)
os.environ.pop('WAYLAND_DISPLAY',None)
os.environ['ASAN_OPTIONS']='detect_leaks=0'
p=repo/'gpu-n150'
r=p/'run011'
assert (out/'close.inc').is_file(), 'Run check.py first'
runpy.run_path(str(r/'client11.py'))['generate'](out/'client.c')
common=['gcc','-std=gnu11','-Wall','-Werror','-O1','-fsanitize=address,undefined',
        '-no-pie','-fno-sanitize-recover=all','-I',include,'-I',r,'-I',out]
for source,dest,libs in (
        (out/'client.c','client-link',['GL.so.1','xcb-present.so.0','xcb.so.1','Xtst.so.6']),
        (r/'window11.c','window-link',['Xtst.so.6']),
        (here/'xlib.c','xlib',[])):
    sp.run([*common,source,*['-l:lib'+v for v in libs+['X11.so.6']],'-o',out/dest],check=True)
    print(source.name,'compile and link PASS',flush=True)
xi='#include <stdio.h>\n#include <assert.h>\n#include <stdlib.h>\n#include <string.h>\n#include <unistd.h>\n'
xi+='#include <X11/Xlib.h>\n#include <X11/extensions/XInput2.h>\n'
xi+='#define CHECK assert\nstatic Display *d; static int opcode;\n#include "xi.inc"\n'
xi+='int main(void) { expect(locate("FixturePad",1),NULL,0); return 0; }\n'
(out/'xinput.c').write_text(xi)
sp.run([*common,out/'xinput.c','-l:libXi.so.6','-l:libX11.so.6','-o',out/'xi-link'],check=True)
print('xi12 locate/expect real XI2 headers compile and link PASS',flush=True)
sp.run([out/'xlib'],check=True,timeout=10)
