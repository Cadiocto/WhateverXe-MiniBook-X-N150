import unittest
from build10 import paths, PATHS, MOVED
import desktop


class Paths(unittest.TestCase):
    def test_exact_five(self):
        target={n:str(MOVED/d) for n,d in PATHS.items()}
        def header(name,place):
            return '#define '+name+' "'+place+'"'
        lines=[header(k,v) for k,v in target.items()]
        self.assertEqual(paths({'header':lines}),target)
        for k,v in target.items():
            with self.assertRaises(ValueError): paths({'a':lines,'b':[header(k,'/tmp')]})
            with self.assertRaises(ValueError): paths({'a':[s for s in lines if s!=header(k,v)]})

    def test_ledger(self):
        # A changed profile must not relax the exact single-driver legacy count.
        with self.assertRaisesRegex(ValueError,'Ninja ledger'):
            desktop.mesa({},'[1/1]',True)
        with self.assertRaisesRegex(ValueError,'Ninja ledger'):
            desktop.mesa({},'\n'.join('[%s/1581]'%n for n in range(1,1582)))
