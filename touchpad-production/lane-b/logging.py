"""Extend the accepted P32 extraction harness with RAW and repeat cases."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'tests/test-p32-logging.py'
s = p.read_text()
s = s.replace("s2 = section('        if (diag.s2_sampled'", """s2 = section('        if (!diag.s2_sampled)' if 'lpss_publish_s2' in src else '        if (diag.s2_sampled'""")
s = s.replace("code = r'''", """repeat = section('typedef struct lpss_repeat {', 'typedef struct lpss_i2c {') if 'lpss_publish_s2' in src else ''
code = r'''""")
s = s.replace('typedef struct {\n    uint64_t sc_active', """''' + repeat + r'''
typedef struct {
''' + ('    lpss_repeat_t sc_repeat[3];' if repeat else '') + r'''
    uint64_t sc_active""")
s = s.replace('    return failures!=0;', '''
    for (unsigned i=0;i<32;i++) {
        if ((1U<<i) & 0x710U) continue;
        s=idle; s.raw_intr_stat=1U<<i;
        check("unexpected-raw",s,3,3,0,0,0,1);
    }
    return failures!=0;''')
s = s.replace("with tempfile.TemporaryDirectory()", """if repeat:
    code = code.replace('    return failures!=0;', '''
    lpss_repeat_t r={0};
    for (int i=0;i<10000;i++)
        if (lpss_publish(&r,0,1,64,0,0,1,6,0,0,0)!=(i==0)) return 4;
    if (r.suppressed!=9999 || !lpss_publish(&r,0,1,8,0,0,1,6,0,0,0) ||
        !lpss_publish(&r,1,1,8,0,0,1,6,0,0,0) ||
        !lpss_publish(&r,0,0,8,0,0,1,6,0,0,0) ||
        lpss_publish(&r,0,1,16,0,0,1,6,0,0,0) ||
        !lpss_publish(&r,0,1,8,0,0,1,6,0,0,0)) return 5;
    puts("PASS repeat change force invalid idle rearm");
    return failures!=0;''')
with tempfile.TemporaryDirectory()""")
exec(compile(s, str(p), 'exec'))
