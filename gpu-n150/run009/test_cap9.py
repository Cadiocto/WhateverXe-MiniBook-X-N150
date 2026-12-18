from pathlib import Path
import json,tempfile,subprocess as sp,unittest
import cap9

DATA=Path(__file__).resolve().parents[1]/'evidence/run009'


def fragment():
    return ('    static bool support_pat_index = true;\n    if (!support_pat_index)\n'
            '        alloc->ext.pat_index = PAT_INDEX_INVALID;\n'
            '    if (support_pat_index && alloc->ext.pat_index != PAT_INDEX_INVALID)\n'
            '        return true;\n    return false;\n}\n'
            'mos_bufmgr_gem_init_i915(int fd, int batch_size)\n    gp.value = &tmp;\n'
            '    gp.param = I915_PARAM_HAS_EXECBUF2;\n    if (!ret)\n        exec2 = true;\n'+
            ''.join('    gp.param = I915_PARAM_TEST;\n    bufmgr_gem->'+k+' = true;\n'
                    for k in cap9.TARGETS)+
            '    gp.param = I915_PARAM_HAS_EXEC_SOFTPIN;\n'+'    gp.param = I915_PARAM_TEST;\n'*4+
            '    struct drm_i915_gem_context_param context_param;')


class Capabilities(unittest.TestCase):
    def test_exact_results(self):
        fixed=cap9.adapt(fragment())
        rows=cap9.exercise(cap9.section(fixed))
        self.assertEqual(len(rows),4)
        self.assertEqual(fixed.count('    tmp = 0;'),15)
        self.assertEqual(rows,json.loads((DATA/'cap-fixed.json').read_text())['after'])
        self.assertFalse(any(row['wrong'] for row in rows))
        self.assertEqual(sum(len(x['wrong']) for x in
            json.loads((DATA/'cap-before.json').read_text())),5)

    def test_pat(self):
        gate=cap9.adapt(fragment()).split('mos_bufmgr_gem_init_i915')[0]
        code='''struct Device {int pci_device;};
struct Request {struct {int pat_index;} ext;};
constexpr int PAT_INDEX_INVALID=-1;
bool attempt(Device *bufmgr_gem,Request *alloc) {
'''+gate+'''
int main(){
    for(int id=0;id<65536;++id) {
        Device d={id};
        Request a={{2}}, b={{-1}};
        if (attempt(&d,&a)!=(id!=0x46d4) || attempt(&d,&b)) return 1;
        if (a.ext.pat_index!=(id==0x46d4?-1:2)) return 2;
    }
}'''
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/'gate'
            sp.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-o',exe,'-'],
                   text=True,input=code,check=True)
            sp.run([exe],check=True)

    def test_drift(self):
        for broken in ('has_bsd =','support_pat_index = true','gp.param = I915_PARAM_TEST',
                       'if (!support_pat_index)'):
            with self.assertRaises(ValueError):
                cap9.adapt(fragment().replace(broken,'different',1))
