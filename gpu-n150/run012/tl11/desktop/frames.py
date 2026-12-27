# SPDX-License-Identifier: MIT
"""Extend the pinned two-context EGLImage oracle. Run only on CPU llvmpipe."""
import sys
import subprocess as sp
from pathlib import Path

directory = Path(sys.argv[1])
assert __debug__ and sys.argv[2] in ('before', 'after')
fixed = sys.argv[2] == 'after'
sp.run([sys.executable, '-IB', 'build_test.py', directory / 'probe.c'], check=True)
s = (directory / 'probe.c').read_text()


def replace(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


replace('int main(void)', r'''#include <time.h>
extern void glDrawBuffers(int, const unsigned *);
extern void glReadBuffer(unsigned);
static long long now(void)
{
    struct timespec t;
    assert(clock_gettime(CLOCK_MONOTONIC, &t) == 0);
    return 1000000000LL * t.tv_sec + t.tv_nsec;
}
int main(void)''')
replace('for (int top=0;', '''for (int trial=0; trial < (FIXED ? 8 : 3); ++trial)
    for (int top=0;''')
replace('pixel(x,top ? y : H-1-y);', 'pixel(x,top ? y : H-1-y) ^ ((trial*2u+top+1u)<<20);')
replace('assert(producer && !glGetError() && eglMakeCurrent(d,NULL,NULL,ctx));', r'''assert(producer && !glGetError() && eglMakeCurrent(d,NULL,NULL,ctx));
            /* No GL error and FBO completeness need not imply a write.
             * Leave the read source or one write target disabled. */
            unsigned ids[] = {frame.desktop_fb, pass.fbo, frame.write_fb, frame.read_fb};
            const unsigned write_none = 0, write_color = GL_COLOR_ATTACHMENT0;
            const int which = trial % 4;
            assert(ids[which]);
''')
site = 'assert(!n150_draw_image(&frame,&pass,source,producer,top,otop));'
assert s.count(site) == 2
s = s.replace(site, r'''            glBindFramebuffer(GL_FRAMEBUFFER, ids[which]);
            if (which == 3)
                glReadBuffer(0);
            else
                glDrawBuffers(1, &write_none);
            assert(!glGetError());
            ''' + site)
replace('assert(!frame.src_fb && !frame.src_rb && n150_present(&frame) < 0);',
        'assert(!frame.src_fb && !frame.src_rb && n150_present(&frame) < 0);\n'
        '\t\t\tlong long submitted = now();')
replace('assert(result == 1 && frame.phase == N150_READY && !frame.fence);',
        'assert(result == 1 && frame.phase == N150_READY && !frame.fence);\n'
        '\t\t\tlong long ready = now();')
start = s.index('for (int y=0;y<H;y++)', s.index('glReadPixels(0,0,H,W,'))
end = s.index('glBindFramebuffer(GL_FRAMEBUFFER,0);', start)
s = s[:start] + r'''unsigned bad = 0;
            for (int y=0; y<H; y++)
                for (int x=0; x<W; x++)
                    bad += dst[(otop ? x : W-1-x)*H + H-1-y] !=
                        (pixel(x,y) ^ ((trial*2u+top+1u)<<20));
            printf("slot=%d top=%d%d bad=%u pixels=%d fence_us=%lld\n",
                which, top, otop, bad, W*H, (ready-submitted)/1000);
            if (FIXED)
                assert(!bad);
            else
                assert(bad > 0);
            glBindFramebuffer(GL_FRAMEBUFFER, ids[which]);
            if (which == 3)
                glReadBuffer(write_color);
            else
                glDrawBuffers(1, &write_color);
            ''' + s[end:]
(directory / 'probe.c').write_text(s)
sp.run(['gcc', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror', '-I.',
        '-I../display/rotate', '-DN150_HOST_ADAPTER', '-DFIXED=' + str(int(fixed)),
        'frame.c', 'x11.c', '../display/rotate/rotate.c', directory / 'probe.c',
        '-Wl,-z,now,-z,defs', '-o', directory / 'probe', '-l:libEGL.so.1',
        '-l:libGLESv2.so.2', '-l:libgbm.so.1', '-l:libxcb.so.1', '-l:libxcb-dri3.so.0',
        '-l:libxcb-present.so.0'], check=True)
result = sp.check_output([directory / 'probe'], text=True, timeout=90)
print(result)
(directory / (sys.argv[2]+'.log')).write_text(result)
rows = [dict(pair.split('=') for pair in line.split())
        for line in result.splitlines() if line.startswith('slot=')]
assert len(rows) == (32 if fixed else 12)
times = sorted(int(r['fence_us']) for r in rows)
print(sys.argv[2], 'llvmpipe submit to GLsync (us), samples', len(times),
      'p50', times[(len(times)-1)//2], 'p95', times[(len(times)*95-1)//100],
      'max', max(times), 'total wrong pixels', sum(int(r['bad']) for r in rows))
