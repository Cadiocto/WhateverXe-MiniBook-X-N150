import unittest
from review import markers, inventory, PROBES, LABEL, TRACE, DDI, STACK


class Review(unittest.TestCase):
    def test_native_markers(self):
        required = ['headless '+LABEL,'display '+LABEL,TRACE,DDI,STACK]
        markers('\n'.join(required),True)
        markers('\n'.join(required[:3]),False)
        for tag in required:
            for changed in (required+[tag],[s for s in required if s!=tag]):
                with self.assertRaises(ValueError):
                    markers('\n'.join(changed),True)
        with self.assertRaises(ValueError):
            markers('\n'.join(required),False)

    def test_inventory(self):
        data = {k:dict(status='NO_PC_MATCH',version='') for k in PROBES}
        self.assertEqual(len(inventory(data)['NO_PC_MATCH']),16)
        data['gbm']=dict(status='LINKED',version='1.0',flags=['-lgbm'],needed=[])
        with self.assertRaises(ValueError):
            inventory(data)
        data['gbm']['needed']=['NEEDED libgbm.so.1']
        self.assertEqual(inventory(data)['LINKED'],['gbm'])
        del data['gbm']
        with self.assertRaises(ValueError):
            inventory(data)
