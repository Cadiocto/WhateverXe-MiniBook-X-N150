"""Execute the preprocessed Gate functions with RAM instead of devices.
No kernel is loaded. Route and context checks use the production C code."""
import sys, pathlib, subprocess as sp
path=pathlib.Path(sys.argv[1]).resolve()
v=pathlib.Path(__file__).parent
def read(n):
    return (path/('immu'+n+'.i')).read_text()
def fn(s,sig):
    i=s.index(sig)
    return s[i:s.index('\n}',i)+2]+'\n'
q=read('_qinv')
d=read('_dvma')
m=read('_dmar')
s=q[:q.index('static void immu_qinv_inv_wait(')]
s+='static struct immu_flushops immu_qinv_flushops;\n'
s+=q[q.index('static uint_t\nimmu_audit_ring('):]
s+=fn(read('_regs'),'uint_t\nimmu_audit_regs(')
s+='static char *dmar_raw; static dmar_table_t *dmar_table;\n'
s+=m[m.index('static uint64_t\nimmu_audit_le('):]
s+=fn(d,'static domain_t *\nimmu_devi_domain(')
s+="""
boolean_t immu_quiesced;
static domain_t *bdf_domain_lookup(immu_devi_t *);
static kthread_t host_thread;
#define threadp() (&host_thread)
int ndi_devi_tryenter(dev_info_t *);
void ndi_devi_exit(dev_info_t *);
void ndi_hold_devi(dev_info_t *);
void ndi_rele_devi(dev_info_t *);
int ndi_dev_is_persistent_node(dev_info_t *);
"""
s+=fn((path/'devcfg.i').read_text(),'boolean_t\ni_ddi_npe_retire_pin_locked(')
s+=fn(read(''),'int\nimmu_quiesce(')
s+=d[d.index('static boolean_t\nimmu_audit_single_sid('):d.index('static void\ncontext_set(')]
s+=(v/'ram.c').read_text()
(path/'ram.c').write_text(s)
for variant in ('A0','A1'):
    print(variant, 'LinuxKPI v2 + Gate host execution', flush=True)
    sp.run(['gcc','-std=gnu11','-O2','-fno-builtin','-fno-pie','-no-pie','-Werror','-fno-strict-aliasing','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-fsanitize=undefined,address','-fno-sanitize-recover=all','ram.c','bridge-'+variant+'.o','-o','ram-'+variant],cwd=path,check=True)
    sp.run([path/('ram-'+variant)],cwd=path,check=True,timeout=20)
