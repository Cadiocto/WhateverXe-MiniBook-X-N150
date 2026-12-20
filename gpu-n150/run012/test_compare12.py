import unittest
import compare12 as a


class Consumer(unittest.TestCase):
    def test_unknown_is_not_void(self):
        old=a.parse('f','int f (/* ??? */);')
        void=a.parse('f','int f(void);')
        self.assertEqual(a.compare(old,void,{}),'UNSPECIFIED')
        self.assertEqual(a.compare(void,None,{}),'NO_CTF')
        with self.assertRaises(ValueError):a.parse('f','int f();')

    def test_nested_callbacks(self):
        f=a.parse('f','int f (unsigned long, void (*) (int, const char *), ...);')
        self.assertEqual(f,['int','unsigned long','void(*)(int,const char*)','...'])
        for t in (f[:-1],f+['int'],['void',*f[1:]],['int','unsigned long','void(*)(int,char*)','...']):
            self.assertEqual(a.compare(f,t,{}),'DIFFERENT')

    def test_child_references(self):
        db={1:'(unknown pointer) refers to 2',2:'(unknown const) refers to 3',3:'typedef kmutex_t refers to 4'}
        self.assertEqual(a.render(db,1),'const kmutex_t*')
        with self.assertRaises(ValueError):a.render({1:db[1]},1)
        with self.assertRaises(ValueError):a.render({1:db[1],2:'(unknown pointer) refers to 1'},1)

    def test_canonical(self):
        alias=a.aliases({1:'typedef modctl_t refers to 2',2:'struct modctl (144 bytes)'})
        self.assertEqual(a.compare(['modctl_t*'],['struct modctl*'],alias),'ALIAS')
        self.assertEqual(a.compare(['modctl_t*'],['struct modctl**'],alias),'DIFFERENT')
        self.assertEqual(a.compare(['modctl_t*'],['struct modctl*'],{}),'DIFFERENT')
        with self.assertRaises(ValueError):a.expand('a',{'a':'b','b':'a'})
