import unittest, tempfile, subprocess as sp
from pathlib import Path
import mesa9


class Ranges(unittest.TestCase):
    def test_signed_bounds(self):
        old='(inst->src[1].d >= INT16_MIN && '+mesa9.MUL+')'
        new=[mesa9.transform(p,old) for p in mesa9.TARGETS if p.endswith('.cpp')]
        self.assertEqual(len(set(new)),1)
        def val(s):return s.replace('inst->src[1].d','x')
        guard=mesa9.transform('util/u_math.h','return x >= 0 && x <= UINT16_MAX;')
        source='''#define INT16_MIN (-32768)
#define UINT16_MAX 65535U
bool nonnegative(int x) {'''+guard+'''}
int main(){
 int refused=0;
 for(int x=-65536;x<=131072;x++){
   if ('''+val(old)+''' != (x>=-32768 && x<=65535)) ++refused;
   if ('''+val(new[0])+''' != (x>=-32768 && x<=65535)) return 1;
   if (nonnegative(x)!=(x>=0 && x<=65535)) return 2;
 }
 return refused==32768?0:3;
}'''
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'ranges'
            sp.run(['g++','-x','c++','-std=c++17','-o',out,'-'],input=source,text=True,check=True)
            sp.run([out],check=True)

    def test_signed_bytes(self):
        snippet='   '+mesa9.CALL+'0, (const int8_t *)src + 8, i, j, (int8_t *)dst + 1, 2);\n'
        name='util/format/u_format_rgtc.c'
        self.assertEqual(mesa9.transform(name,snippet*9).count('signed char *'),18)
        for bad in [snippet*8,(snippet*9).replace('src + 8','src + 9',1)]:
            with self.assertRaises(ValueError):
                mesa9.transform(name,bad)

    def test_audit(self):
        with self.assertRaises(ValueError):
            mesa9.diagnostics('unknown warning: other')
        row='../mesa-26.2.7/src/file.h:9:15: warning: mismatch [-Wsign-compare]\n'
        a=mesa9.diagnostics(row*2)
        self.assertEqual(a['total'],2)
        self.assertEqual(a['sites'][0][-1],2)
