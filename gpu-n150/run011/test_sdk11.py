import unittest
from sdk11 import canonical,dictionary,closure,WARNING,actions


class CTFSnapshot(unittest.TestCase):
    def test_parent(self):
        text='\n- Types --\n  <1> unsigned int encoding=0x0 offset=0 bits=32\n'
        before=canonical(WARNING+text,True)
        self.assertEqual(before,canonical(text+WARNING,True))
        for bad in (text,text+WARNING*2,text+WARNING+'warning: no',text+WARNING+'garbage'):
            with self.assertRaises(ValueError):canonical(bad,True)
        self.assertNotEqual(before,canonical(WARNING+text.replace('32','64'),True))

    def test_cycle_member_and_callback(self):
        rows=('  [1] int encoding=SIGNED offset=0 bits=32\n  <2> typedef T refers to 1\n'
              '  <3> struct Node (8 bytes)\n\tval type=4 off=0 bits (0.0 bytes)\n'
              '  [4] struct Node * refers to 3\n  [5] int () returns: 1 args: (2, 4, ...)\n'
              '  <6> (unknown array) contents: 5, index: 1\n')
        table=dictionary(rows)
        self.assertEqual(closure(table,[6]),set(range(1,7)))
        del table[4]
        with self.assertRaises(ValueError):closure(table,[6])
        with self.assertRaises(ValueError):dictionary(rows*2)

    def test_target_or_mode_difference(self):
        raw='set name=pkg.fmri value=a\nfile f mode=0644\nlink path=x target=y\ndir path=x\n'
        for change in (raw.replace('=0644','=0755'),raw.replace('=y','=z')):
            self.assertNotEqual(actions(raw),actions(change))
        self.assertEqual(actions(raw),actions(raw.replace('value=a','value=b')))
