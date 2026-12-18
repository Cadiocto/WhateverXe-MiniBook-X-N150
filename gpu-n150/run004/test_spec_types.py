"""Fictional local type IDs. Pin type contents, not numeric positions."""
import unittest
from spec_types import signatures

PARENT="""  <1> struct vnode (216 bytes)
  <23> struct vnode * refers to 1
  <140> typedef dev_t refers to 14
  <14> typedef ulong_t refers to 17
  [17] unsigned long encoding=0x0 offset=0 bits=64
  <6> enum vtype
  <11> typedef vtype_t refers to 6"""
FUNCTIONS="""  [0] makespecvp (41) returns: 23 args: (140, 11)
  [1] specfind (39) returns: 23 args: (140, 11)"""


class Prototype(unittest.TestCase):
    def test_ref(self):
        self.assertEqual(len(signatures(PARENT,'',FUNCTIONS)),2)

    def test_wrong_parent(self):
        for text in ('', PARENT.replace('bits=64','bits=32'),
                     PARENT.replace('struct vnode *','struct vnode **'),
                     PARENT.replace('refers to 14','refers to 140'),
                     PARENT.replace('enum vtype','enum d_type')):
            with self.assertRaises(ValueError):
                signatures(text,'',FUNCTIONS)

    def test_collision(self):
        with self.assertRaises(ValueError):
            signatures(PARENT,'  [17] int',FUNCTIONS)

    def test_bad_args(self):
        for f in (FUNCTIONS.replace('140, 11','11, 140'),FUNCTIONS.replace('140, 11','140, 11, ...'),
                  FUNCTIONS+'\n'+FUNCTIONS,FUNCTIONS.splitlines()[1]):
            with self.assertRaises(ValueError):
                signatures(PARENT,'',f)


if __name__=='__main__':
    unittest.main()
