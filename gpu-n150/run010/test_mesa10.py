import mesa10 as m
import unittest

class Conversions(unittest.TestCase):
    def test_exact(self):
        for name,edits in m.TARGETS.items():
            raw='\n'.join(a for a,_,count in edits for _ in range(count))
            changed=m.transform(name,raw)
            for before,after,count in edits:
                self.assertEqual(changed.count(after),count)
            for wrong in ('',changed,raw+raw):
                with self.assertRaises(ValueError): m.transform(name,wrong)

    def test_signed(self):
        # Plain char is signed on the target. An unsigned cast would turn -1 into 255.
        for name,edits in m.TARGETS.items():
            if 'dladdr' in edits[0][0] or 'decoder' in name: continue
            self.assertRegex(edits[0][1],r'(\(int\)|static_cast<int>)')
            self.assertNotIn('unsigned',edits[0][1])

    def test_expat(self):
        rules=dict((a,b) for a,b,n in m.TARGETS['intel/decoder/intel_decoder.c'])
        self.assertIn('%ju col %ju byte %jd',rules['line %ld col %ld byte %ld/%zu'])
        self.assertIn('intmax_t)',rules['XML_GetCurrentByteIndex('])
        self.assertEqual(rules['int line_number;'],'uintmax_t line_number;')

    def test_softpipe(self):
        name='gallium/drivers/softpipe/sp_setup.c'
        raw=''.join(('if (setup->softpipe->'+k+' > 0) v[setup->softpipe->'+k+'];\n')*3
                    for k in ('layer_slot','viewport_index_slot'))
        result=m.transform(name,raw)
        self.assertEqual(result.count('[(int)'),6)
        self.assertEqual(result.count(' > 0)'),6)
        with self.assertRaises(ValueError):m.transform(name,raw.replace('v[','v[x+',1))
