"""Load short C fixtures in a separate process. No GPU or installed Mesa."""
from pathlib import Path
import tempfile,unittest,subprocess as sp
import fini9

# Only the caller's ownership is represented. An unrelated user of the same
# cache must survive unloading the uninitialized DSO.
LIB='''static int *refs;
static void glsl_type_singleton_decref(void){ --*refs; }
static void glsl_type_singleton_init_or_ref(void){ ++*refs; }
@fini@
void exercise(int *n,int warm,int early){
   refs=n;
   if(warm){
@acquire@
   }
   if(early) one_time_fini();
}
'''
MAIN='''#include <dlfcn.h>
#include <stdlib.h>
int main(int argc, char **argv){
   if (argc != 5) return 90;
   int count = atoi(argv[2]), warm = atoi(argv[3]), early = atoi(argv[4]);
   for (int i=0; i!=8; ++i) {
      void *h=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
      if(!h) return 91;
      void (*exercise)(int *,int,int)=dlsym(h,"exercise");
      if(!exercise) return 92;
      int refs=count;
      exercise(&refs,warm,early);
      if(refs != count + warm*(1-early)) return 93;
      if(dlclose(h)) return 94;
      if (refs != count) return 95;
   }
   return 0;
}
'''


class Finalizer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=tempfile.TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        cls.root=Path(d.name)
        cls.exe=cls.root/'host'
        def cc(out,src,*opts):
            sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-x','c','-','-o',out,*opts],
                   input=src,text=True,check=True)
        cc(cls.exe,MAIN,'-ldl')
        for label,fini,ref in [('old',fini9.FINI,fini9.REF),('new',fini9.OWNED,fini9.ACQUIRE)]:
            cc(cls.root/(label+'.so'),LIB.replace('@fini@',fini).replace('@acquire@',ref),
               '-DHAVE_NOATEXIT','-fPIC','-shared')

    def check(self,label,others,warm,early,expected=0):
        result=sp.run([self.exe,self.root/(label+'.so'),str(others),str(warm),str(early)],timeout=15)
        self.assertEqual(result.returncode,expected)

    def test_no_context(self):
        self.check('old',0,0,0,95)
        self.check('new',0,0,0)

    def test_unrelated_owner(self):
        self.check('old',1,0,0,95)
        self.check('new',1,0,0)

    def test_init(self):
        for other in (0,1,7):
            self.check('old',other,1,0)
            self.check('new',other,1,0)

    def test_repeated_fini(self):
        for other in (0,1):
            self.check('old',other,1,1,95)
            self.check('new',other,1,1)
            self.check('new',other,0,1)

    def test_exact_input(self):
        f=self.root/'src/mesa/main/context.c'
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(fini9.FINI+fini9.REF)
        with self.assertRaises(ValueError):
            fini9.apply(self.root,None,None)
